#!/usr/bin/env python3
"""bench/memory's programs built with each of D579's passes off and on
(docs/m3-fold.md §FL3–§FL5 for the survey's prototype, §FL10 for the passes
as built).

    ./fold/build.py [--only P,...] [--variant base|fold] [--census]

`run.py build` builds each program as the compiler's defaults do: the fold
pass and the `Dict` transient (D579, D582). This builds it again, natively and
on node, with `GENG_CORE_PASSES` naming the passes a variant has:

    base   neither: the defaults before D579
    fold   the fold pass alone (`Core.Pass.FoldSpec`), no transient
    all    both, as the defaults are, for the census

into the places `run.py time` reads a variant from, so

    ./run.py time --columns node-base,node-fold,node,base,fold,stock

times them beside the defaults and holds every answer to node's. With
`--census`, the build also writes the fold pass's census of call sites and
copies to `fold/census/<program>-<variant>.tsv` and the transient pass's of
loops to `fold/census/<program>-<variant>-transient.tsv` (ignored by git). It
then prints what the code is beside `run.py build`'s: the emitted C, the
binary's text, and the JavaScript.

`foldspec.patch` is the survey's prototype (§FL2), kept as the survey left
it: the pass is in the fork now, and the patch no longer applies.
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

# Each variant's passes, natively and on node.
VARIANTS = {
    "base": ("specialize,mono,inline,float,mutual,case,tailcall", "specialize,float,mutual,case,tailcall"),
    "fold": ("specialize,foldspec,mono,inline,float,mutual,case,tailcall", "specialize,foldspec,float,mutual,case,tailcall"),
    "all": (
        "specialize,foldspec,transient,mono,inline,float,mutual,case,tailcall",
        "specialize,foldspec,transient,float,mutual,case,tailcall",
    ),
}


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
    parser.add_argument("--variant", default="fold", choices=sorted(VARIANTS), help="the passes, and the column's name")
    args = parser.parse_args()
    only = args.only.split(",") if args.only else ["map_sum", "word_count", "cache", "seen", "undo", "records", "self", "fmt"]
    native = mem.run.TARGETS["geng-c"]
    js = mem.run.TARGETS["geng-hs"]
    (HERE / "census").mkdir(exist_ok=True)
    print(f"{'':<12}{'C KB':>16}{'text KB':>16}{'JS KB':>16}")
    for name in only:
        p = mem.BY_NAME[name]
        census = HERE / "census" / f"{name}-{args.variant}.tsv"
        tcensus = HERE / "census" / f"{name}-{args.variant}-transient.tsv"
        census.unlink(missing_ok=True)
        tcensus.unlink(missing_ok=True)
        passes_native, passes_node = VARIANTS[args.variant]
        log = mem.WORK / name / "cc-fold.args"
        where = project(p, "native", native)
        env = {**mem.native_env(log), "GENG_CORE_PASSES": passes_native}
        if args.census:
            env["GENG_FOLDSPEC_CENSUS"] = str(census)
            env["GENG_TRANSIENT_CENSUS"] = str(tcensus)
        mem.sh(native.gren() + ["make", p.module, "--output=program", "--debug-info"], where, env)
        out = mem.WORK / name / "variants" / args.variant
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        shutil.copyfile(where / "program", out / "program")
        (out / "program").chmod(0o755)
        node = project(p, "node", js)
        mem.sh(js.gren() + ["make", p.module, "--output=program"], node, {**js.env(), "GENG_CORE_PASSES": passes_node})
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
