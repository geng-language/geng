#!/usr/bin/env python3
"""Assemble Geng's source tarball, geng-VERSION-src.tar.gz (docs/releasing.md §RL12).

The tarball keeps this tree's layout (`compiler/`, `std/`, `internal/`), so every
`[sources]` path in a manifest resolves as it does in a checkout. It holds what git
tracks at HEAD (`git archive`), so build products and caches never get in. The
separate packages under `vendor/` are not in it: the toolchain's build reads none
of them (releasing.md §RL22.3). Beside it:

- `compiler/c/`, the compiler's own C (m4-self-host.md §SH90, Dnene233): what
  this checkout's `compiler/app` writes for the sources in the tarball, with the
  runtime's, and `compile.sh`, the two commands that make it a program. So a
  build needs a C compiler and no Geng, and `build.sh` holds that the program
  it makes builds itself again byte for byte.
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
import shlex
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
    # The editor files go into an install's `share/geng/editors/`.
    (".", ["compiler", "std", "internal", "LICENSE", "THIRD-PARTY-NOTICES.md", "LICENSES",
           "CHANGELOG.md", "tools/vim", "tools/textmate"]),
]

def git(checkout: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(checkout), *args], check=True, capture_output=True, text=True
    ).stdout


# In the C compiler's place while the compiler writes its C: compiles what is
# beside the program (the collector), and stops at the program, keeping its
# directory and the command.
KEEP_C = """#!/bin/sh
for a in "$@"; do case "$a" in -*) ;; */program.c)
    cp -R "$(dirname "$a")" "$KEEP"
    for b in "$@"; do printf '%s\\n' "$b"; done > "$KEEP.link"
    exit 1;; esac; done
for b in "$@"; do printf '%s\\n' "$b"; done > "$KEEP.collector"
exec "$REAL_CC" "$@"
"""


def compiler_c(top: Path, tmp: Path) -> int:
    """`compiler/c/` of the tarball, made from the sources that are in it."""
    app = COMPILER / "app"
    if not app.exists():
        sys.exit("no compiler/app; run compiler/build_front_end.sh")
    work = tmp / "c"
    for part in ("compiler", "internal", "std"):
        shutil.copytree(top / part, work / part, symlinks=True)
    keep_cc = tmp / "keep-cc"
    keep_cc.write_text(KEEP_C)
    keep_cc.chmod(0o755)
    kept = tmp / "kept"
    clang = ROOT / ".devbox/nix/profile/default/bin/clang"
    env = {k: v for k, v in os.environ.items() if not k.startswith("GENG_")}
    env |= {"GENG_STD": str(work / "std"), "GENG_HOME": str(tmp / "home"), "GENG_CC": str(keep_cc),
            "KEEP": str(kept), "REAL_CC": str(clang) if clang.exists() else "cc", "NO_COLOR": "1"}
    made = subprocess.run([str(app), "make", "Main", "--output=app"], cwd=work / "compiler/native",
                          env=env, capture_output=True, text=True)
    if not (tmp / "kept.link").exists():
        sys.exit(f"compiler/app wrote no C for the compiler:\n{(made.stdout + made.stderr)[-3000:]}")

    dest = top / "compiler/c"
    shutil.copytree(kept, dest, ignore=shutil.ignore_patterns("*.o", "*.tsv"))
    # Where each line of the C comes from is 83 MB of it, and is for a
    # debugger; the machine code is the same without (§SH87).
    program = dest / "program.c"
    with open(kept / "program.c", "rb") as whole, open(program, "wb") as out:
        out.writelines(line for line in whole if not line.startswith(b"#line "))

    # A package's C is included from where it is, which in the tarball is two
    # directories up.
    for file in sorted(f for f in dest.rglob("*") if f.is_file() and f != program):
        text = file.read_bytes()
        file.write_bytes(text.replace(f"{work.resolve()}/".encode(), b"../../"))
    for file in (f for f in dest.rglob("*") if f.is_file()):
        if str(tmp).encode() in file.read_bytes():
            sys.exit(f"compiler/c/{file.relative_to(dest)} names this build's directory")

    def command(name: str) -> str:
        words = []
        given = (tmp / f"kept.{name}").read_text().splitlines()
        for k, word in enumerate(given):
            if word.startswith("-ffile-prefix-map="):
                continue
            if name == "link" and k > 0 and given[k - 1] == "-o":
                words.append('"$out"')
                continue
            word = word.removeprefix("app.native-build/")
            words.append("." if word == "app.native-build" else shlex.quote(word))
            if str(tmp) in word:
                sys.exit(f"compiler/c: the C compiler's command names this build's directory: {word}")
        return 'NIX_HARDENING_ENABLE= "$cc" ' + " ".join(words)

    (dest / "compile.sh").write_text(f"""#!/bin/sh
# Compiles the compiler from its own C: sh compile.sh OUTPUT. The commands are
# the ones `geng make` runs (docs/m4-self-host.md §SH90); GENG_CC is the C
# compiler, or else the first of clang, gcc and cc on PATH.
set -eu
case $1 in /*) out=$1 ;; *) out=$PWD/$1 ;; esac
cd "$(dirname "$0")"
cc=${{GENG_CC:-}}
for c in clang gcc cc; do
    [ -n "$cc" ] || ! command -v "$c" >/dev/null || cc=$c
done
[ -n "$cc" ] || {{ echo "compile.sh: no C compiler: clang, gcc or cc on PATH, or GENG_CC" >&2; exit 1; }}
{command("collector")}
{command("link")}
""")
    (dest / "compile.sh").chmod(0o755)
    return program.stat().st_size


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, required=True)
    # the compiler's own version, which `geng --version` prints: a VERSION
    # that said otherwise disagreed with it (ffi.md §F9.8, Dgmk76)
    parser.add_argument("--version", default=json.loads((COMPILER / "package.json").read_text())["version"])
    parser.add_argument("--allow-dirty", action="store_true")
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

        c_bytes = compiler_c(top, Path(tmp))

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
              f"{c_bytes // 1000000} MB of them the compiler's C")


if __name__ == "__main__":
    main()
