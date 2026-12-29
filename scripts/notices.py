#!/usr/bin/env python3
"""Every piece of Geng that comes from elsewhere has its notice
(THIRD-PARTY-NOTICES.md, LICENSES/; releasing.md §RL22.25).

    scripts/notices.py

The check fails on:

- a package of `std/` or `internal/` without a LICENSE;
- a licence file the notices name that is not in LICENSES/, or one in
  LICENSES/ that they do not name;
- a path in the notices' ```paths block that is not in git, or whose licence
  file is not in LICENSES/.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOTICES = ROOT / "THIRD-PARTY-NOTICES.md"
LICENSES = ROOT / "LICENSES"


def check():
    problems = []
    tracked = set(subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True,
                                 text=True, check=True).stdout.split("\n"))
    text = NOTICES.read_text()

    for pkg in sorted([*ROOT.glob("std/*/geng.toml"), *ROOT.glob("internal/*/geng.toml")]):
        if not (pkg.parent / "LICENSE").is_file():
            problems.append(f"{pkg.parent.relative_to(ROOT)} has no LICENSE")

    named = set(re.findall(r"`([A-Za-z0-9._-]+\.txt)`", text))
    present = {str(p.relative_to(LICENSES)) for p in LICENSES.rglob("*.txt")}
    problems += [f"the notices name LICENSES/{n}, which is not there" for n in sorted(named - present)]
    problems += [f"LICENSES/{n} is named by nothing in the notices" for n in sorted(present - named)]

    block = re.search(r"```paths\n(.*?)```", text, re.S)
    if not block:
        problems.append("THIRD-PARTY-NOTICES.md has no ```paths block")
    else:
        for line in block.group(1).splitlines():
            if not line.split():
                continue
            path, licence = line.split()
            if path not in tracked:
                problems.append(f"the paths block names {path}, which git does not track")
            if licence not in present:
                problems.append(f"the paths block names LICENSES/{licence}, which is not there")

    for p in problems:
        print(p)
    print(f"notices: {len(present)} licence files, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(check())
