#!/usr/bin/env python3
"""The standard library's documentation site: `geng generate docs --html` on
every standard package, into one tree (`docs/geng-doc.md` §DC24, Dnene155).

    scripts/docs-site.py                  # into .harness-work/docs-site/<version>/
    scripts/docs-site.py --out DIR        # into DIR/<version>/
    scripts/docs-site.py --only core url  # these packages alone
    scripts/docs-site.py --publish ~/prj/packages.geng-lang.org

`--publish SITE` builds the whole tree, and only when it builds with no link
that goes nowhere, puts it in SITE/site/<version>/, copies the newest version
to SITE/site/latest/ (Pages has no redirects) and writes SITE/site/index.html,
which lists the versions and sends a reader to latest/. Until a release can
be fetched by the site's own workflow, the pages are committed there
(`releasing.md` Dnene167); the repository's deploy only uploads them.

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
import html
import os
import re
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "harness"))
import docs  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", type=Path, default=REPO / ".harness-work" / "docs-site")
    p.add_argument("--only", nargs="*", default=None, help="these packages alone")
    p.add_argument("--publish", type=Path, default=None, metavar="SITE", help="put the tree in this site repository's site/")
    a = p.parse_args()
    if a.publish and a.only:
        p.error("--publish documents every package; leave out --only")
    version = docs.toolchain_version()
    out = (a.out / version).resolve()
    names = a.only or list(docs.SITE_PACKAGES)
    problems = docs.site_build(out, names, os.environ.get("GENG_APP"))
    problems += [f"a link goes nowhere: {link}" for link in docs.site_links(out)]
    for prob in problems:
        print(prob)
    if a.publish:
        if problems:
            sys.exit("\nnot published: the tree has problems")
        publish(out, a.publish.expanduser().resolve() / "site", version)
    else:
        print(f"\n{out}/index.html")


def version_key(name: str) -> tuple[int, ...]:
    return tuple(int(n) for n in name.split("."))


def publish(tree: Path, site: Path, version: str) -> None:
    """The tree as site/<version>/, the newest version again as site/latest/,
    and site/index.html listing them."""
    site.mkdir(parents=True, exist_ok=True)
    dest = site / version
    shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(tree, dest)
    versions = sorted((d.name for d in site.iterdir() if d.is_dir() and re.fullmatch(r"\d+\.\d+\.\d+", d.name)), key=version_key)
    newest = versions[-1]
    shutil.rmtree(site / "latest", ignore_errors=True)
    shutil.copytree(site / newest, site / "latest")
    rows = "".join(
        f'    <li><a href="{html.escape(v)}/index.html">{html.escape(v)}</a>{" (latest)" if v == newest else ""}</li>\n'
        for v in reversed(versions)
    )
    (site / "index.html").write_text(f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Geng standard library documentation</title>
  <meta http-equiv="refresh" content="0; url=latest/index.html">
  <link rel="canonical" href="latest/index.html">
  <link rel="icon" href="https://geng-lang.org/favicon.ico" sizes="any">
  <link rel="icon" href="latest/favicon.svg" type="image/svg+xml">
  <link rel="icon" href="https://geng-lang.org/logos/favicon-32.png" type="image/png" sizes="32x32">
  <link rel="apple-touch-icon" href="https://geng-lang.org/logos/favicon-180.png">
  <link rel="stylesheet" href="latest/docs.css">
</head>
<body>
  <main>
  <h1>Geng standard library documentation</h1>
  <p>The newest is <a href="latest/index.html">latest</a>, which is {html.escape(newest)}. Every version:</p>
  <ul>
{rows}  </ul>
  <p><a href="https://geng-lang.org">geng-lang.org</a></p>
  </main>
</body>
</html>
""")
    print(f"\npublished {version} into {site}; latest is {newest}")


if __name__ == "__main__":
    main()
