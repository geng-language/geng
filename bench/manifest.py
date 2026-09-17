#!/usr/bin/env python3
"""Write a benchmark's `geng.toml`: an application that depends on packages in
this tree through `[sources]` path entries (`docs/m1b-manifest.md` §MF8).

    bench/manifest.py DIR NAME=PATH ...                  a project in DIR
    bench/manifest.py DIR --from MANIFEST NAME=PATH ...  the application MANIFEST
                                                         describes, moved to DIR

A dependency's range starts at its checkout's own version. `core` is never
listed: it is the build's `GENG_CORE` (D297). With `--from`, the source
directories and path sources are rewritten to be relative to DIR, which is what
lets a copy of the compiler's manifest build the compiler from elsewhere.
"""
import json
import os
import sys
import tomllib
from pathlib import Path


def version_range(package: Path) -> str:
    version = tomllib.loads((package / "geng.toml").read_text())["package"]["version"]
    major, minor, _ = (int(part) for part in version.split("."))
    upper = f"0.{minor + 1}.0" if major == 0 else f"{major + 1}.0.0"
    return f"{version} <= v < {upper}"


def main() -> None:
    args = sys.argv[1:]
    home = Path(args.pop(0)).resolve()
    home.mkdir(parents=True, exist_ok=True)
    source_dirs = ["src"]
    dependencies: dict[str, str] = {}
    sources: dict[str, str] = {}
    if args and args[0] == "--from":
        args.pop(0)
        manifest = Path(args.pop(0)).resolve()
        base = manifest.parent
        outline = tomllib.loads(manifest.read_text())
        source_dirs = [
            os.path.relpath(base / d, home)
            for d in outline["application"].get("source-directories", ["src"])
        ]
        dependencies.update(outline.get("dependencies", {}))
        for name, source in outline.get("sources", {}).items():
            sources[name] = os.path.relpath(base / source["path"], home)
    for arg in args:
        name, path = arg.split("=", 1)
        dependencies[name] = version_range(Path(path))
        sources[name] = str(Path(path).resolve())
    lines = [
        "[application]",
        'geng = "0.6.0 <= v < 0.7.0"',
        'runtime = "node"',
        f"source-directories = {json.dumps(source_dirs)}",
        "",
        "[dependencies]",
    ]
    lines += [f"{json.dumps(n)} = {json.dumps(r)}" for n, r in dependencies.items()]
    lines += ["", "[sources]"]
    lines += [f"{json.dumps(n)} = {{ path = {json.dumps(p)} }}" for n, p in sources.items()]
    (home / "geng.toml").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
