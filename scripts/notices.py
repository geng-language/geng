#!/usr/bin/env python3
"""Every piece of Geng that comes from elsewhere has its notice
(THIRD-PARTY-NOTICES.md, LICENSES/; releasing.md §RL22.25).

    scripts/notices.py            # check, without the network
    scripts/notices.py --update   # write LICENSES/haskell/ and the table

The check fails on:

- a package of `std/` or `internal/` without a LICENSE;
- a licence file the notices name that is not in LICENSES/, or one in
  LICENSES/ that they do not name;
- a path in the notices' ```paths block that is not in git;
- a Haskell package the backend links (the closure of `exe:geng` in
  compiler/dist-newstyle/cache/plan.json) that the table between the
  `haskell` markers does not list at that version, or one it lists that the
  backend does not link, or a row whose licence file is missing.

`--update` writes that table and each package's licence, from the package's
Hackage tarball: cabal's copy for one the plan takes from Hackage, and
Hackage's for one GHC ships (fetched into .harness-work/notices/). `rts` is
not on Hackage; its licence is GHC's own, from GHC's repository at the
release's tag. `system-cxx-std-lib` has no code: it is how GHC links
libstdc++, which the notices list with the system's libraries.
"""
import json
import re
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOTICES = ROOT / "THIRD-PARTY-NOTICES.md"
LICENSES = ROOT / "LICENSES"
HASKELL = LICENSES / "haskell"
PLAN = ROOT / "compiler/dist-newstyle/cache/plan.json"
CABAL_CACHE = Path.home() / ".cache/cabal/packages/hackage.haskell.org"
FETCHED = ROOT / ".harness-work/notices"
BEGIN, END = "<!-- haskell:begin -->", "<!-- haskell:end -->"
NO_CODE = {"system-cxx-std-lib": "no code: how GHC links libstdc++ (below)"}


def linked():
    """(name, version, from Hackage?) of every package `exe:geng` links."""
    plan = json.loads(PLAN.read_text())
    units = {u["id"]: u for u in plan["install-plan"]}
    exe = [i for i, u in units.items() if u.get("component-name") == "exe:geng"]
    if len(exe) != 1:
        sys.exit(f"{PLAN} has {len(exe)} exe:geng components, not one")
    seen, todo = set(), exe
    while todo:
        i = todo.pop()
        if i in seen:
            continue
        seen.add(i)
        u = units[i]
        deps = list(u.get("depends", [])) + list(u.get("exe-depends", []))
        for c in u.get("components", {}).values():
            deps += c.get("depends", [])
        todo += deps
    out = set()
    for i in seen:
        u = units[i]
        if u.get("style") == "local":
            continue
        out.add((u["pkg-name"], u["pkg-version"], u.get("pkg-src", {}).get("type") == "repo-tar"))
    ghc = plan["compiler-id"].removeprefix("ghc-")
    return sorted(out), ghc


def tarball(name, version, hackage):
    if hackage:
        return CABAL_CACHE / name / version / f"{name}-{version}.tar.gz"
    FETCHED.mkdir(parents=True, exist_ok=True)
    path = FETCHED / f"{name}-{version}.tar.gz"
    if not path.exists():
        url = f"https://hackage.haskell.org/package/{name}-{version}/{name}-{version}.tar.gz"
        path.write_bytes(urllib.request.urlopen(url).read())
    return path


def from_tarball(path, name, version):
    """The package's licence text and the licence its .cabal declares."""
    with tarfile.open(path) as t:
        top = f"{name}-{version}/"
        cabal = t.extractfile(top + f"{name}.cabal").read().decode()
        declared = re.search(r"^license\s*:\s*(\S+)", cabal, re.M | re.I)
        files = re.findall(r"^license-files?\s*:\s*(.+)$", cabal, re.M | re.I)
        names = [f.strip() for line in files for f in line.split(",") if f.strip()]
        if not names:
            names = [m[len(top):] for m in t.getnames()
                     if re.fullmatch(re.escape(top) + r"(LICEN[CS]E|COPYING)[^/]*", m)]
        texts = [t.extractfile(top + n).read().decode() for n in names]
    if not texts:
        sys.exit(f"{name}-{version} has no licence file")
    return "\n\n".join(texts), declared.group(1) if declared else "see the file"


def update():
    packages, ghc = linked()
    HASKELL.mkdir(parents=True, exist_ok=True)
    for old in HASKELL.iterdir():
        old.unlink()
    rows = []
    for name, version, hackage in packages:
        if name in NO_CODE:
            rows.append(f"| {name} | {version} | — | {NO_CODE[name]} |")
            continue
        if name == "rts":
            url = f"https://gitlab.haskell.org/ghc/ghc/-/raw/ghc-{ghc}-release/LICENSE"
            text, declared = urllib.request.urlopen(url).read().decode(), "BSD-3-Clause"
            source = f"GHC {ghc}'s"
        else:
            text, declared = from_tarball(tarball(name, version, hackage), name, version)
            source = "Hackage" if hackage else f"ships with GHC {ghc}"
        (HASKELL / f"{name}.txt").write_text(text)
        rows.append(f"| {name} | {version} | {declared} | `haskell/{name}.txt` ({source}) |")
    table = "\n".join(["| package | version | licence | `LICENSES/` |", "|---|---|---|---|", *rows])
    text = NOTICES.read_text()
    a, b = text.index(BEGIN) + len(BEGIN), text.index(END)
    NOTICES.write_text(text[:a] + "\n" + table + "\n" + text[b:])
    print(f"wrote {len(rows)} rows and {sum(1 for _ in HASKELL.iterdir())} licences")
    return 0


def check():
    problems = []
    tracked = set(subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True,
                                 text=True, check=True).stdout.split("\n"))
    text = NOTICES.read_text()

    for pkg in sorted([*ROOT.glob("std/*/geng.toml"), *ROOT.glob("internal/*/geng.toml")]):
        if not (pkg.parent / "LICENSE").is_file():
            problems.append(f"{pkg.parent.relative_to(ROOT)} has no LICENSE")

    named = set(re.findall(r"`((?:haskell/)?[A-Za-z0-9._-]+\.txt)`", text))
    present = {str(p.relative_to(LICENSES)) for p in LICENSES.rglob("*.txt")}
    problems += [f"the notices name LICENSES/{n}, which is not there" for n in sorted(named - present)]
    problems += [f"LICENSES/{n} is named by nothing in the notices" for n in sorted(present - named)]

    block = re.search(r"```paths\n(.*?)```", text, re.S)
    if not block:
        problems.append("THIRD-PARTY-NOTICES.md has no ```paths block")
    else:
        for line in block.group(1).splitlines():
            path = line.split()[0] if line.split() else ""
            if path and path not in tracked:
                problems.append(f"the paths block names {path}, which git does not track")

    a, b = text.index(BEGIN), text.index(END)
    listed = set(re.findall(r"^\| ([a-z0-9-]+) \| ([0-9.]+) \|", text[a:b], re.M))
    if PLAN.exists():
        packages, _ = linked()
        want = {(n, v) for n, v, _ in packages}
        problems += [f"the backend links {n} {v}, which the table does not list (--update)"
                     for n, v in sorted(want - listed)]
        problems += [f"the table lists {n} {v}, which the backend does not link (--update)"
                     for n, v in sorted(listed - want)]
    else:
        problems.append(f"no {PLAN.relative_to(ROOT)}: build the backend first")
    for name, _ in sorted(listed):
        if name not in NO_CODE and not (HASKELL / f"{name}.txt").is_file():
            problems.append(f"no LICENSES/haskell/{name}.txt (--update)")

    for p in problems:
        print(p)
    print(f"notices: {len(listed)} Haskell packages, {len(present)} licence files, "
          f"{len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(update() if sys.argv[1:] == ["--update"] else check())
