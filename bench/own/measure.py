#!/usr/bin/env python3
"""The ownership checker over the programs the census built, to measure a
change to its rules (docs/m4-own.md §OW31).

    ./bench/own/measure.py build [--only NAME,...]    # dump every build's Core, once
    ./bench/own/measure.py run NAME [--app APP]        # the checker's lines into NAME/
    ./bench/own/measure.py diff A B [-v]               # what moved between two runs
    ./bench/own/measure.py report NAME [-v] [--kind K] # violations, writes and G lines

`build` builds bench/memory's `self` and `fmt`, every ported suite of
harness/suites.py on node and natively, and visiterm's builder probe natively,
with the fork's own `geng` (GENG_BIN) and each run writing its Core under
`measure/dump/<program>/build-*/` (GENG_DUMP_WIRE). The check is off for these
builds (GENG_UNCHECKED_OWNERSHIP), so that a program the rules refuse is still
dumped. The suites are run as well, since suites.py builds and runs in one step.
The Core changes only when the fork's lowering does, so `build` is run once and
`run` as often as the checker changes.

`run NAME` runs `packages/own/report`'s app (`node app DIR`, built first with
the checker as it is) over every dumped build and writes each program's lines,
every build's once, to `measure/NAME/<program>.tsv`. `--app` names another
build of it, a copy of the app from before a change.

`diff A B` holds two runs to each other, program by program and in total: the
lines only one of them has, by kind. A change to the rules is measured as the
lines it moves (§OW29.2, §OW30).

`report NAME` reads a run and takes each line once however many programs hold
it: every violation (`V`) by tree and kind, every write to a builder (`W`) by
whether the handle's binder had one, and the polymorphic definitions that may
keep a value of a type parameter twice (`G`).

This replaces `census.py`, which built the same programs with
`census.patch`'s Haskell census and held the checker to it (§OW22), and
went with it (§OW31).
"""

import argparse
import collections
import concurrent.futures
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = HERE / "measure"
DUMP = OUT / "dump"
FORK = REPO / "vendor" / "gren-lang" / "compiler"
APP = REPO / "packages" / "own" / "report" / "app"
DEVBOX_BIN = REPO / ".devbox" / "nix" / "profile" / "default" / "bin"
VISITERM = Path("/home/gram/prj/visiterm/probes/geng/core")

DUMP_WRAP = """#!/bin/sh
# The fork's geng, each run writing its Core to a directory of its own.
dir=$(mktemp -d "{root}/build-XXXXXX")
GENG_DUMP_WIRE="$dir" exec {geng} "$@"
"""


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def dumping(program: str) -> str:
    """A `GENG_BIN` that dumps each build's Core under `dump/<program>/`."""
    root = DUMP / program
    shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True)
    wrap = DUMP / f"{program}.sh"
    wrap.write_text(DUMP_WRAP.format(geng=FORK / "geng", root=root))
    wrap.chmod(0o755)
    return str(wrap)


def builds(program: str) -> int:
    return sum(1 for d in (DUMP / program).glob("build-*") if any(d.glob("*.corepb")))


def build(only: set[str]) -> None:
    DUMP.mkdir(parents=True, exist_ok=True)
    os.environ["GENG_UNCHECKED_OWNERSHIP"] = "1"
    want = lambda name: not only or name in only
    mem = load("memrun", REPO / "bench" / "memory" / "run.py")
    js = mem.run.TARGETS["geng-hs"]
    for name in ("self", "fmt"):
        if not want(name):
            continue
        p = mem.BY_NAME[name]
        where = p.project("node", js)
        mem.sh(js.gren() + ["make", p.module, "--output=program"], where, {**js.env(), "GENG_BIN": dumping(name)})
        print(f"{name}: {builds(name)} builds", flush=True)
    if want("visiterm"):
        env = {
            **os.environ,
            "PATH": f"{DEVBOX_BIN}:{os.environ['PATH']}",
            "GENG_BIN": dumping("visiterm"),
            "GENG_CORE": str(REPO / "vendor/gren-lang/core"),
            "GENG_CC": str(DEVBOX_BIN / "clang"),
            "NIX_HARDENING_ENABLE": "",
        }
        subprocess.run(["node", str(FORK / "app"), "make", "Hot", f"--output={OUT / 'visiterm-probe'}"], cwd=VISITERM, env=env, check=True)
        print(f"visiterm: {builds('visiterm')} builds", flush=True)
    suites = load("suites", REPO / "harness" / "suites.py")
    plain = suites.env
    for suite in suites.SUITES:
        name = f"suite-{suite.name}"
        if suite.kind == "beam" or not want(name):
            continue
        suites.env = lambda report=None, geng=dumping(name): {**plain(report), "GENG_BIN": geng}
        _, ok, lines, secs = suites.run_suite(suite, False)
        print(f"suite {suite.name}: {'ok' if ok else 'FAILED'} in {secs:.0f} s, {builds(name)} builds", flush=True)
        if not ok:
            print("\n".join(lines[:10]))


def check_one(app: Path, d: Path) -> set[str]:
    env = {**os.environ, "PATH": f"{DEVBOX_BIN}:{os.environ['PATH']}"}
    done = subprocess.run(["systemd-run", "--user", "--scope", "-p", "MemoryMax=6G", "-q", "node", str(app), str(d)], env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"the checker failed on {d}: {done.stderr[-400:]}")
    return set(done.stdout.splitlines())


def run(name: str, app: Path) -> None:
    if not DUMP.is_dir():
        sys.exit("no dumps: run `measure.py build` first")
    out = OUT / name
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    dirs = [d for d in sorted(DUMP.glob("*/build-*")) if any(d.glob("*.corepb"))]
    lines: dict[str, set[str]] = collections.defaultdict(set)
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        for d, got in zip(dirs, pool.map(lambda d: check_one(app, d), dirs)):
            lines[d.parent.name] |= got
    for program, got in sorted(lines.items()):
        (out / f"{program}.tsv").write_text("".join(l + "\n" for l in sorted(got)))
    print(f"{name}: {len(dirs)} builds of {len(lines)} programs, {sum(len(v) for v in lines.values())} lines")


def diff(a: str, b: str, verbose: bool) -> None:
    for fa in sorted((OUT / a).glob("*.tsv")):
        fb = OUT / b / fa.name
        la = set(fa.read_text().splitlines())
        lb = set(fb.read_text().splitlines()) if fb.exists() else set()
        only_a, only_b = sorted(la - lb), sorted(lb - la)
        if not only_a and not only_b:
            continue
        kinds = lambda ls: " ".join(f"{k} {n}" for k, n in sorted(collections.Counter(l.split("\t")[0] for l in ls).items()))
        print(f"{fa.stem}: only {a} {len(only_a)} ({kinds(only_a)}), only {b} {len(only_b)} ({kinds(only_b)})")
        if verbose:
            for line in only_a:
                print(f"  {a}  {line}")
            for line in only_b:
                print(f"  {b}  {line}")
    every_a = set().union(*(set(f.read_text().splitlines()) for f in (OUT / a).glob("*.tsv")))
    every_b = set().union(*(set(f.read_text().splitlines()) for f in (OUT / b).glob("*.tsv")))
    print(f"all, each line once: {a} {len(every_a)}, {b} {len(every_b)}, only {a} {len(every_a - every_b)}, only {b} {len(every_b - every_a)}")


def group(module: str) -> str:
    if module.startswith("app["):
        return module.split("]")[0] + "]"
    return module.partition(":")[0].rsplit("/", 1)[-1]


def read(name: str):
    """Every line once: V by (module, def, root, path, kind), W by (module,
    def, where), G by (module, def), with the programs that hold it."""
    vs, ws, gs = {}, {}, {}
    for f in sorted((OUT / name).glob("*.tsv")):
        program = f.stem
        local = lambda module: module if not module.startswith("app:") else f"app[{program}]:{module[4:]}"
        for line in f.read_text().splitlines():
            parts = line.split("\t")
            if parts[0] == "V":
                _, module, d, root, path, kind, at, note = (parts + [""] * 8)[:8]
                vs.setdefault((local(module), d, root, path, kind), (at, note, set()))[2].add(program)
            elif parts[0] == "G":
                _, module, d, dup, allv = (parts + [""] * 5)[:5]
                gs[(local(module), d)] = (dup.split(), allv.split())
            elif parts[0] == "W":
                _, module, d, root, what, at, verdict = parts[:7]
                ws.setdefault((local(module), d, at), (root, what, verdict, set()))[3].add(program)
    return vs, ws, gs


def report(name: str, verbose: bool, kind: str | None) -> None:
    vs, ws, gs = read(name)
    by_group = collections.defaultdict(collections.Counter)
    for (module, *_rest, k) in vs:
        by_group[group(module)][k] += 1
    kinds = sorted({k for c in by_group.values() for k in c})
    print("violations, each once, by tree and kind")
    print(f"{'tree':<28}" + "".join(f"{k:>18}" for k in kinds))
    for g in sorted(by_group):
        print(f"{g:<28}" + "".join(f"{by_group[g][k]:>18}" for k in kinds))
    writes = collections.defaultdict(collections.Counter)
    for (module, _, _), (_, _, verdict, _) in ws.items():
        writes[group(module)][verdict] += 1
    print("\nwrites to a builder, each once, by tree")
    for g in sorted(writes):
        c = writes[g]
        print(f"{g:<28} proved {c['proved']:>5}   shared {c['shared']:>5}")
    poly = collections.defaultdict(collections.Counter)
    for (module, _), (dup, _) in gs.items():
        if module.startswith("app[") and "Test" in module:
            continue
        poly[group(module)]["polymorphic"] += 1
        poly[group(module)]["duplicating"] += bool(dup)
    print("\npolymorphic definitions, each once, and those that may keep a value of a type parameter twice (G)")
    for g in sorted(poly):
        print(f"{g:<28} {poly[g]['polymorphic']:>6} {poly[g]['duplicating']:>6}")
    if verbose:
        print()
        for (module, d), (dup, allv) in sorted(gs.items()):
            if dup:
                print(f"G {module}.{d}  {' '.join(dup)}  of  {' '.join(allv)}")
    if verbose or kind:
        print()
        for key, (at, note, _programs) in sorted(vs.items()):
            if kind and key[4] != kind:
                continue
            module, d, root, path, k = key
            print(f"{k:<18} {module}.{d} {root}{'.' + path if path else ''}  {at}  {note}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--only", default="")
    r = sub.add_parser("run")
    r.add_argument("name")
    r.add_argument("--app", type=Path, default=APP)
    d = sub.add_parser("diff")
    d.add_argument("a")
    d.add_argument("b")
    d.add_argument("-v", action="store_true")
    p = sub.add_parser("report")
    p.add_argument("name")
    p.add_argument("-v", action="store_true")
    p.add_argument("--kind")
    a = ap.parse_args()
    if a.cmd == "build":
        build(set(filter(None, a.only.split(","))))
    elif a.cmd == "run":
        run(a.name, a.app.resolve())
    elif a.cmd == "diff":
        diff(a.a, a.b, a.v)
    else:
        report(a.name, a.v, a.kind)


if __name__ == "__main__":
    main()
