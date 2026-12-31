#!/usr/bin/env python3
"""Pack Geng for Windows, geng-VERSION-windows-x64.zip (docs/m4-windows.md §WN30).

    release/windows/zip.py path/to/geng.exe OUTDIR [--allow-dirty]

The zip unpacks to geng-VERSION/: `bin/geng.exe`, the program given, which is
cross-compiled from this tree; `std/` and `help/`, which it finds beside `bin`;
and what an install on Linux carries (release/tree/build.sh). Files are git's
at HEAD; with --allow-dirty, the working tree's. Its bytes depend only on its
contents.

The README's "What else to install" is INSTALL.md's "On Windows", and this
stops when the two are not the same.
"""
import argparse
import json
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE_FILES = {"geng.toml", "LICENSE", "README.md", "CHANGELOG.md"}


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True, text=True).stdout


def section(path: Path, heading: str) -> str:
    """The text under a `##` heading, to the next one."""
    _, found, rest = path.read_text().partition(f"\n## {heading}\n")
    if not found:
        sys.exit(f"{path} has no \"## {heading}\"")
    return rest.partition("\n## ")[0].strip()


def place(path: str) -> str | None:
    """Where a file of the tree goes in the install, if it does."""
    parts = path.split("/")
    if parts[0] == "std" and len(parts) > 2 and (parts[2] == "src" or path.split("/", 2)[2] in PACKAGE_FILES):
        return path
    if path.startswith("compiler/help/"):
        return path.removeprefix("compiler/")
    if parts[0] == "LICENSES" or path in ("LICENSE", "THIRD-PARTY-NOTICES.md", "CHANGELOG.md"):
        return path
    if path.startswith(("tools/vim/", "tools/textmate/")):
        return "editors/" + path.removeprefix("tools/")
    # without it every build checks core's goals again (releasing.md §RL22.33)
    if path == "compiler/core-proved":
        return "bin/core-proved"
    if path == "release/windows/README.md":
        return "README.md"
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("program", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--allow-dirty", action="store_true")
    args = parser.parse_args()

    program = args.program.read_bytes()
    if program[:2] != b"MZ":
        sys.exit(f"{args.program} is not a Windows program")
    if section(ROOT / "INSTALL.md", "On Windows") != section(ROOT / "release/windows/README.md", "What else to install"):
        sys.exit("release/windows/README.md's \"What else to install\" is not INSTALL.md's \"On Windows\"")
    dirty = git("status", "--porcelain").strip()
    if dirty and not args.allow_dirty:
        sys.exit(f"the tree has changes git does not hold:\n{dirty}")
    notices = subprocess.run([sys.executable, str(ROOT / "scripts/notices.py")], capture_output=True, text=True)
    if notices.returncode != 0:
        sys.exit(f"scripts/notices.py:\n{notices.stdout}{notices.stderr}")

    version = json.loads((ROOT / "compiler/package.json").read_text())["version"]
    files = {
        "bin/geng.exe": program,
        "VERSION": f"{version}\n".encode(),
        "SOURCES": f".\t{git('rev-parse', 'HEAD').strip()}{chr(9) + 'dirty' if dirty else ''}\n".encode(),
    }
    for path in git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0"):
        to = place(path) if path else None
        if to and (ROOT / path).is_file():
            files[to] = (ROOT / path).read_bytes()
    for needed in ("bin/core-proved", "README.md", "LICENSE", "LICENSES/Boehm-GC.txt", "std/core/LICENSE", "help/native.md"):
        if needed not in files:
            sys.exit(f"the zip would have no {needed}")

    when = time.gmtime(int(git("log", "-1", "--format=%ct")))[:6]
    args.out.mkdir(parents=True, exist_ok=True)
    out = args.out / f"geng-{version}-windows-x64.zip"
    with zipfile.ZipFile(out, "w") as packed:
        for name in sorted(files):
            info = zipfile.ZipInfo(f"geng-{version}/{name}", when)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            packed.writestr(info, files[name], compresslevel=9)
    print(f"{out}: {out.stat().st_size:,} bytes, {len(files)} files")


if __name__ == "__main__":
    main()
