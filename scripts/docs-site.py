#!/usr/bin/env python3
"""The standard library's documentation site: `geng generate docs --html` on
every standard package, into one tree (`docs/geng-doc.md` §DC24, Dnene155).

    scripts/docs-site.py                  # into .harness-work/docs-site/<version>/
    scripts/docs-site.py --out DIR        # into DIR/<version>/
    scripts/docs-site.py --only core url  # these packages alone

Each package is copied out of the tree with its README, its dependencies given
as `[sources]` paths to the tree's checkouts, and documented into the same
directory, which `geng generate docs --html` writes again whole each time, so
the packages link to each other and share one search. The version is the
toolchain's (`Meta.geng`), since the standard packages are versioned as the
toolchain is (`releasing.md` §RL14.12). The docs gate builds the same tree
and checks its links (`harness/docs.py`, `site`).

It runs the fork's `app` unless `GENG_APP` names another bundle.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "harness"))
import docs  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", type=Path, default=REPO / ".harness-work" / "docs-site")
    p.add_argument("--only", nargs="*", default=None, help="these packages alone")
    a = p.parse_args()
    out = (a.out / docs.toolchain_version()).resolve()
    names = a.only or list(docs.SITE_PACKAGES)
    problems = docs.site_build(out, names, os.environ.get("GENG_APP"))
    problems += [f"a link goes nowhere: {link}" for link in docs.site_links(out)]
    for prob in problems:
        print(prob)
    print(f"\n{out}/index.html")


if __name__ == "__main__":
    main()
