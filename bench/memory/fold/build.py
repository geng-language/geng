#!/usr/bin/env python3
"""D575's survey (docs/m3-fold.md): bench/memory's programs built again with
the prototype pass that copies a loop for the function it is handed.

    ./fold/build.py [--only P,...] [--census]

Needs the fork built with `fold/foldspec.patch` applied; the pass runs only
where `GENG_CORE_PASSES` names it, which this script does. After `run.py
build`, it builds each program natively and on node with `foldspec` added to
the target's passes, into the places `run.py time` reads a variant from, so

    ./run.py time --columns node,node-fold,stock,fold

`--variant fold4` builds the pass restricted to D575's four folds instead
(`GENG_FOLDSPEC_ONLY`), as columns `fold4` and `node-fold4`.

times them beside the stock build and holds every answer to node's. With
`--census`, it also writes the pass's census of call sites and copies to
`fold/census/<program>.tsv` (ignored by git). It then prints what the code
grew by: the emitted C, the binary's text, and the JavaScript.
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

NATIVE = "specialize,foldspec,mono,inline,float,mutual,case,tailcall"
NODE = "specialize,foldspec,float,mutual,case,tailcall"
# D575's four: the loops `Array.foldl`, `indexedFoldl` and `foldr` run, and
# `Dict.foldl`; every other loop that takes a function is left alone.
FOLDS = "Array.foldlHelp,Array.indexedFoldlHelp,Array.foldrHelp,Dict.foldl"


def text_size(binary: Path) -> int:
    out = subprocess.run(["size", "-A", str(binary)], capture_output=True, text=True).stdout
    for line in out.splitlines():
        parts = line.split()
        if parts and parts[0] == ".text":
            return int(parts[1])
    return 0


def c_size(build: Path) -> int:
    return (build / "program.c").stat().st_size


def project(p, kind: str, target) -> Path:
    """`Program.project`, into `fold-<kind>`, with that kind's `Main`."""
    where = mem.WORK / p.name / f"fold-{kind}"
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(p.source, where / "src")
    main = p.native_main if kind == "native" else p.node_main
    if main is not None:
        shutil.copyfile(main, where / "src" / "Main.geng")
    target.write_manifest(where, p.packages)
    return where


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only")
    parser.add_argument("--census", action="store_true")
    parser.add_argument("--variant", default="fold", help="the column's name: `fold`, or `fold4` for the folds alone")
    args = parser.parse_args()
    only = args.only.split(",") if args.only else ["map_sum", "word_count", "cache", "undo", "records", "self", "fmt"]
    native = mem.run.TARGETS["geng-c"]
    js = mem.run.TARGETS["geng-hs"]
    (HERE / "census").mkdir(exist_ok=True)
    print(f"{'':<12}{'C KB':>16}{'text KB':>16}{'JS KB':>16}")
    for name in only:
        p = mem.BY_NAME[name]
        census = HERE / "census" / f"{name}{'' if args.variant == 'fold' else '-' + args.variant}.tsv"
        extra = {"GENG_FOLDSPEC_ONLY": FOLDS} if args.variant == "fold4" else {}
        census.unlink(missing_ok=True)
        log = mem.WORK / name / "cc-fold.args"
        where = project(p, "native", native)
        env = {**mem.native_env(log), "GENG_CORE_PASSES": NATIVE, **extra}
        if args.census:
            env["GENG_FOLDSPEC_CENSUS"] = str(census)
        mem.sh(native.gren() + ["make", p.module, "--output=program", "--debug-info"], where, env)
        out = mem.WORK / name / "variants" / args.variant
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        shutil.copyfile(where / "program", out / "program")
        (out / "program").chmod(0o755)
        node = project(p, "node", js)
        mem.sh(js.gren() + ["make", p.module, "--output=program"], node, {**js.env(), "GENG_CORE_PASSES": NODE, **extra})
        nout = mem.WORK / name / "node-variants" / args.variant
        shutil.rmtree(nout, ignore_errors=True)
        nout.mkdir(parents=True)
        shutil.copyfile(node / "program", nout / "program")
        stock = mem.WORK / name / "native"
        cs, cf = c_size(stock / "program.native-build"), c_size(where / "program.native-build")
        ts, tf = text_size(stock / "program"), text_size(where / "program")
        js_s, js_f = (mem.WORK / name / "node" / "program").stat().st_size, (node / "program").stat().st_size
        print(
            f"{name:<12}{cs / 1024:>7.0f}{cf / 1024:>7.0f}{(cf - cs) / cs:>+7.1%}"
            f"{ts / 1024:>7.0f}{tf / 1024:>7.0f}{(tf - ts) / ts:>+7.1%}"
            f"{js_s / 1024:>7.0f}{js_f / 1024:>7.0f}{(js_f - js_s) / js_s:>+7.1%}",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
