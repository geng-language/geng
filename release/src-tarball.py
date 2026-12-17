#!/usr/bin/env python3
"""Assemble Geng's source tarball, geng-VERSION-src.tar.gz (docs/releasing.md §RL12).

The tarball keeps this tree's layout (`compiler/`, `std/`, `internal/`), so every
`[sources]` path in a manifest resolves as it does in a checkout. It holds what git
tracks at HEAD (`git archive`), so build products and caches never get in. The
separate packages under `vendor/` are not in it: the toolchain's build reads none
of them (releasing.md §RL22.3). Beside it:

- `compiler/app`, the front end's seed. The front end is Geng
  compiled to JavaScript and only a front end can build it (the comment at the
  top of `build_front_end.sh`); the build builds a new one with the seed and
  then the new one with itself, and says whether the result is the seed.
- `hackage/`, the Haskell packages the backend's build plan takes from Hackage,
  as their source tarballs, so the build needs no network.
- `SOURCES`, each checkout's path and commit, and whether it had changes git
  did not hold (`--allow-dirty` only).
- `release/tree/`'s files at the top: `build.sh`, `README.md`, `examples/`.

    release/src-tarball.py --out DIR [--version V] [--allow-dirty]
"""

import argparse
import gzip
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMPILER = ROOT / "compiler"

# (checkout, paths within it to take; None for all of it)
CHECKOUTS: list[tuple[str, list[str] | None]] = [
    # This tree: the compiler, the standard library and the internal packages
    # it builds against, folded in since releasing.md §RL21 (Dnene96).
    (".", ["compiler", "std", "internal", "LICENSE", "THIRD-PARTY-NOTICES.md", "LICENSES"]),
]

HACKAGE_CACHE = Path.home() / ".cache/cabal/packages/hackage.haskell.org"


def git(checkout: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(checkout), *args], check=True, capture_output=True, text=True
    ).stdout


def hackage_packages() -> list[tuple[str, str]]:
    """The (name, version) of every package the backend's plan takes from Hackage."""
    plan = json.loads((COMPILER / "dist-newstyle/cache/plan.json").read_text())
    if not plan["compiler-id"].startswith("ghc-9.10."):
        sys.exit(f"the plan was made with {plan['compiler-id']}, not GHC 9.10")
    found = set()
    for unit in plan["install-plan"]:
        if unit.get("pkg-src", {}).get("type") == "repo-tar":
            found.add((unit["pkg-name"], unit["pkg-version"]))
    return sorted(found)


def check_seed(seed: Path) -> None:
    """Refuse a seed the checkout's sources do not build back into itself.

    The tarball's build makes a front end with the seed and says whether it is
    the seed. That says something only if the seed was built from the sources
    beside it, so it is checked here the same way: the seed builds `Main` with
    the backend beside it, and the result must be the seed byte for byte. A
    seed older than a commit to the front end, `core` or a package it uses
    fails, and `build_front_end.sh` makes a current one."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "app"
        built = subprocess.run(
            ["node", str(seed), "make", "Main", f"--output={out}"],
            cwd=COMPILER, capture_output=True, text=True,
            env={**os.environ, "GENG_BIN": str(COMPILER / "geng")},
        )
        if built.returncode != 0:
            sys.exit(f"the seed could not build the front end:\n{built.stdout}{built.stderr}")
        if out.read_bytes() != seed.read_bytes():
            sys.exit(f"{seed} is not what the sources build; run build_front_end.sh "
                     "(or pass --skip-seed-check)")


def write_revisions(hackage: Path, packages: list[tuple[str, str]]) -> int:
    """Hackage's latest revision of each package's `.cabal`, beside its tarball
    as `NAME-VERSION.cabal`, when it is not the one the tarball holds.

    A revision changes a published package's metadata, mostly to widen or
    narrow its bounds, and the plan was solved against the revisions: without
    them `vector-stream` 0.1.0.1 asks for a `base` older than GHC 9.10's.
    They are read from cabal's copy of Hackage's index, `01-index.tar`, where
    the last entry for a file is its latest revision."""
    wanted = {f"{p}/{v}/{p}.cabal": (p, v) for p, v in packages}
    latest: dict[str, bytes] = {}
    with tarfile.open(HACKAGE_CACHE / "01-index.tar") as index:
        for member in index:
            if member.name in wanted:
                latest[member.name] = index.extractfile(member).read()
    count = 0
    for name, (p, v) in wanted.items():
        with tarfile.open(hackage / f"{p}-{v}.tar.gz") as t:
            original = t.extractfile(f"{p}-{v}/{p}.cabal").read()
        if latest[name] != original:
            (hackage / f"{p}-{v}.cabal").write_bytes(latest[name])
            count += 1
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, required=True)
    # the compiler's own version, which `geng --version` prints: a VERSION
    # that said otherwise disagreed with it (ffi.md §F9.8, Dgmk76)
    parser.add_argument("--version", default=json.loads((COMPILER / "package.json").read_text())["version"])
    parser.add_argument("--allow-dirty", action="store_true")
    parser.add_argument("--skip-seed-check", action="store_true")
    args = parser.parse_args()

    name = f"geng-{args.version}-src"
    with tempfile.TemporaryDirectory() as tmp:
        top = Path(tmp) / name
        top.mkdir()
        sources = []
        for rel, paths in CHECKOUTS:
            checkout = ROOT / rel
            commit = git(checkout, "rev-parse", "HEAD").strip()
            dirty = git(checkout, "status", "--porcelain", "--untracked-files=no", "--", *(paths or ["."])).strip()
            if dirty and not args.allow_dirty:
                sys.exit(f"{rel} has changes git does not hold:\n{dirty}")
            sources.append(f"{rel}\t{commit}{'\tdirty' if dirty else ''}")
            dest = top / rel
            dest.mkdir(parents=True, exist_ok=True)
            archive = subprocess.run(
                ["git", "-C", str(checkout), "archive", "--format=tar", "HEAD", *(paths or [])],
                check=True, capture_output=True,
            ).stdout
            with tarfile.open(fileobj=io.BytesIO(archive)) as t:
                t.extractall(dest, filter="tar")

        # every piece from elsewhere has its notice (§RL22.25)
        notices = subprocess.run([sys.executable, str(ROOT / "scripts/notices.py")],
                                 capture_output=True, text=True)
        if notices.returncode != 0:
            sys.exit(f"scripts/notices.py:\n{notices.stdout}{notices.stderr}")

        seed = COMPILER / "app"
        if not args.skip_seed_check:
            check_seed(seed)
        shutil.copy2(seed, top / "compiler/app")

        hackage = top / "hackage"
        hackage.mkdir()
        packages = hackage_packages()
        for pkg, ver in packages:
            tarball = HACKAGE_CACHE / pkg / ver / f"{pkg}-{ver}.tar.gz"
            if not tarball.exists():
                sys.exit(f"{tarball} is not in cabal's cache; run cabal fetch {pkg}-{ver}")
            shutil.copy2(tarball, hackage / tarball.name)
        revisions = write_revisions(hackage, packages)
        (hackage / "constraints").write_text("".join(f"{p} =={v}\n" for p, v in packages))

        for item in (ROOT / "release/tree").iterdir():
            if item.is_dir():
                shutil.copytree(item, top / item.name)
            else:
                shutil.copy2(item, top / item.name)
        (top / "VERSION").write_text(args.version + "\n")
        (top / "SOURCES").write_text("\n".join(sources) + "\n")

        # A tarball whose bytes depend only on its contents: names sorted,
        # owners and times fixed (the time is this tree's HEAD's).
        when = int(git(ROOT, "log", "-1", "--format=%ct").strip())

        def normal(info: tarfile.TarInfo) -> tarfile.TarInfo:
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            info.mtime = when
            info.mode = 0o755 if info.isdir() or info.mode & 0o100 else 0o644
            return info

        args.out.mkdir(parents=True, exist_ok=True)
        out = args.out / f"{name}.tar.gz"
        entries = sorted(p for p in top.rglob("*"))
        with open(out, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=when, filename="") as gz:
            with tarfile.open(fileobj=gz, mode="w", format=tarfile.PAX_FORMAT) as t:
                t.add(top, arcname=name, recursive=False, filter=normal)
                for p in entries:
                    t.add(p, arcname=f"{name}/{p.relative_to(top)}", recursive=False, filter=normal)
        print(f"{out}: {out.stat().st_size // 1024} KB, {len(entries)} entries, "
              f"{len(packages)} Hackage packages, {revisions} of them revised")


if __name__ == "__main__":
    main()
