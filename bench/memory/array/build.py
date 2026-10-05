#!/usr/bin/env python3
"""The self-compile and `geng fmt` built again over patched copies of
`core-wire` and `gren-format-lib`, for D578's survey (docs/m3-array.md).

    ./array/build.py [--only self,fmt] --variant builder|library|both

The patches are against each package as the repository has it, with the
package's directory name first (`core-wire/`, `gren-format-lib/`):

    builder   builder.patch: the sites a compiler-inserted array transient
              could reach (§AR3), written by hand with `Array.Builder`, the
              transient `core` already has: the ceiling of such a pass
    library   library.patch: the two largest sites no pass could reach,
              changed in the library instead
    both      both patches

Each variant's copies go to `.harness-work/bench-memory/array/<variant>/`,
and the programs into the places `run.py time` reads a variant from, so

    ./run.py time --only self,fmt --columns node,node-builder,node-library,node-both,stock,builder,library,both

times them beside the defaults and holds every answer to node's. The
census binaries (`--census`) go to `transient/census/census2-<variant>/`, for
`transient/census/arraysites.py`.
"""

import argparse
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
spec = importlib.util.spec_from_file_location("memrun", HERE.parent / "run.py")
mem = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mem)

PACKAGES = {
    "core-wire": ("github.com/geng-language/core-wire", REPO / "packages" / "core-wire"),
    "gren-format-lib": ("github.com/gilramir/gren-format-lib", REPO / "vendor" / "gilramir" / "gren-format-lib"),
}
PATCHES = {"builder": ["builder.patch"], "library": ["library.patch"], "both": ["builder.patch", "library.patch"]}


def copies(variant: str) -> Path:
    root = mem.WORK / "array" / variant
    if root.exists():
        subprocess.run(["chmod", "-R", "u+w", str(root)], check=True)
        shutil.rmtree(root)
    root.mkdir(parents=True)
    for name, (_, source) in PACKAGES.items():
        shutil.copytree(source, root / name, ignore=shutil.ignore_patterns(".git", ".gren", ".devbox", "gren_packages", "node_modules"))
    for patch in PATCHES[variant]:
        done = subprocess.run(["patch", "-p1", "-s", "--no-backup-if-mismatch", "-i", str(HERE / patch)], cwd=root, capture_output=True, text=True)
        if done.returncode != 0:
            sys.exit(f"!! {patch}: {done.stdout}{done.stderr}")
    return root


def project(p, kind: str, target, root: Path) -> Path:
    """`Program.project` into `array-<kind>`, its sources moved to the copies."""
    where = mem.WORK / p.name / f"array-{kind}"
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(p.source, where / "src")
    main = p.native_main if kind == "native" else p.node_main
    if main is not None:
        shutil.copyfile(main, where / "src" / "Main.geng")
    packages = dict(p.packages)
    for name, (full, _) in PACKAGES.items():
        if full in packages:
            packages[full] = root / name
    target.write_manifest(where, packages)
    manifest = (where / "geng.toml").read_text()
    for name, (full, source) in PACKAGES.items():
        # A package another names by path (gren-format-lib for fmt) is written
        # by `write_manifest` from its own table; point it at the copy too.
        manifest = manifest.replace(f'{{ path = "{source}" }}', f'{{ path = "{root / name}" }}')
    (where / "geng.toml").write_text(manifest)
    return where


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", default="self,fmt")
    parser.add_argument("--variant", required=True, choices=sorted(PATCHES))
    parser.add_argument("--census", action="store_true")
    args = parser.parse_args()
    native = mem.run.TARGETS["geng-c"]
    js = mem.run.TARGETS["geng-hs"]
    root = copies(args.variant)
    for name in args.only.split(","):
        p = mem.BY_NAME[name]
        log = mem.WORK / name / f"cc-array-{args.variant}.args"
        where = project(p, "native", native, root)
        mem.sh(native.gren() + ["make", p.module, "--output=program", "--debug-info"], where, mem.native_env(log))
        out = mem.WORK / name / "variants" / args.variant
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        shutil.copyfile(where / "program", out / "program")
        (out / "program").chmod(0o755)
        if args.census:
            census = HERE.parent / "transient" / "census" / f"census2-{args.variant}" / name
            shutil.rmtree(census, ignore_errors=True)
            census.mkdir(parents=True)
            build = where / "program.native-build"
            (build / "geng.c").write_text(mem.patched_runtime((build / "geng.c").read_text()))
            cc = log.read_text().split("\0")[:-1]
            new, skip = [], False
            for a in cc:
                if skip:
                    new.append(str(census / "program"))
                    skip = False
                elif a == "-o":
                    new.append(a)
                    skip = True
                else:
                    new.append(a)
            extra = ["-DGENG_MEM_CENSUS", "-DGENG_NO_NURSERY", "-fno-omit-frame-pointer", "-include", str(HERE.parent / "runtime" / "bump.h"), str(HERE.parent / "transient" / "census" / "mem2.c")]
            mem.sh([str(mem.run.devbox_bin() / "clang"), *extra, *new], where, {**os.environ, **mem.run.c_env()})
        node = project(p, "node", js, root)
        mem.sh(js.gren() + ["make", p.module, "--output=program"], node, js.env())
        nout = mem.WORK / name / "node-variants" / args.variant
        shutil.rmtree(nout, ignore_errors=True)
        nout.mkdir(parents=True)
        shutil.copyfile(node / "program", nout / "program")
        print(f"built {name} {args.variant}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
