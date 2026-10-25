#!/usr/bin/env python3
"""docs/m4-own.md §OW3 item 1: the ownership census.

    ./own/census.py known GENG                     # the census's own check, first
    ./own/census.py build GENG [--only NAME,...]   # GENG: a geng built with census.patch
    ./own/census.py report [-v] [--kind KIND]

`known` builds `known/src/Main.geng`, one function a shape with a known
answer (a fold, a read after a write, two writes from one builder, Q1's
`withDefault` example, a row read out of a screen, `update`, record fields, a
closure in a fold, two closures over one builder, a generic function that keeps
its argument twice), and holds the census's lines for it to
`known/expected.tsv`.

`build` builds bench/memory's `self` and `fmt`, every ported suite of
harness/suites.py on node, and visiterm's builder probe natively, with GENG_BIN
the census compiler and GENG_OWN_CENSUS writing `census/<program>.tsv`
(ignored by git). The suites are run as well, since suites.py builds and runs
in one step.

`report` reads them all and takes each line once however many programs hold
it: every violation (`V`) by where it is and its kind, and every write to a
builder (`W`) by whether the handle's binder had one.

`census.patch` is `Core.Pass.OwnCensus` against the fork at 4afee030: a
report, not a pass, run on Core as lowered, before any pass, which leaves the
Core as it was.

`--borrow` (GENG_OWN_BORROW=1) adds D925's borrow rule (m4-own.md §OW11):
escape summaries for function parameters, borrowing closures, borrowed
elements and borrowed results. `known --borrow` holds it to
`known/expected-borrow.tsv`; `build --borrow` and `report --borrow` use
`census-borrow/`, beside the plain census's `census/`.

`--open` (GENG_OWN_OPEN=1, with the borrow rule) measures §OW8's two open
rules (m4-own.md §OW14): a `plain-after` violation where a field that is not
affine is read after its record was moved, and a `G` line for every
polymorphic definition with the type parameters it may keep a value of twice.
`known --open` holds it to `known/expected-open.tsv`; `build --open` and
`report --open` use `census-open/`.
"""

import argparse
import collections
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CENSUS = HERE / "census"
VISITERM = Path("/home/gram/prj/visiterm/probes/geng/core")


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def count(out: Path) -> str:
    if not out.exists():
        return "no census"
    kinds = collections.Counter(l.split("\t", 1)[0] for l in out.read_text().splitlines())
    return f"{kinds['V']} V, {kinds['W']} W"


def native_env(geng: str, out: Path) -> dict:
    return {
        **os.environ,
        "PATH": f"{REPO / '.devbox/nix/profile/default/bin'}:{os.environ['PATH']}",
        "GENG_BIN": geng,
        "GENG_CORE": str(REPO / "vendor/gren-lang/core"),
        "GENG_CC": str(REPO / ".devbox/nix/profile/default/bin/clang"),
        "NIX_HARDENING_ENABLE": "",
        "GENG_OWN_CENSUS": str(out),
    }


def known(geng: str, borrow: bool = False, opened: bool = False) -> None:
    CENSUS.mkdir(exist_ok=True)
    out = CENSUS / ("known-open.tsv" if opened else "known-borrow.tsv" if borrow else "known.tsv")
    out.unlink(missing_ok=True)
    c = REPO / "vendor" / "gren-lang" / "compiler"
    env = {**native_env(geng, out), **({"GENG_OWN_BORROW": "1"} if borrow or opened else {}), **({"GENG_OWN_OPEN": "1"} if opened else {})}
    subprocess.run(["node", str(c / "app"), "make", "Main", f"--output={CENSUS / 'known-program'}"], cwd=HERE / "known", env=env, check=True)
    got = sorted("\t".join([p[2], p[3], p[5]]) for p in (l.split("\t") for l in out.read_text().splitlines()) if p[0] == "V" and p[1] == "app:Main")
    got = sorted(got + ["\t".join(["R", p[2], p[3]]) for p in (l.split("\t") for l in out.read_text().splitlines()) if p[0] == "R" and p[1] == "app:Main"])
    got = sorted(got + ["\t".join(["G", p[2], p[3]]) for p in (l.split("\t") for l in out.read_text().splitlines()) if p[0] == "G" and p[1] == "app:Main" and p[3]])
    want = (HERE / "known" / ("expected-open.tsv" if opened else "expected-borrow.tsv" if borrow else "expected.tsv")).read_text().splitlines()
    if got == want:
        print(f"known: {len(got)} lines, as expected")
    else:
        print("known: DIFFERS")
        for line in sorted(set(got) ^ set(want)):
            print(("  got  " if line in got else "  want ") + line)
        sys.exit(1)


def build(geng: str, only: set[str]) -> None:
    CENSUS.mkdir(exist_ok=True)
    want = lambda name: not only or name in only
    mem = load("memrun", REPO / "bench" / "memory" / "run.py")
    js = mem.run.TARGETS["geng-hs"]
    for name in ("self", "fmt"):
        if not want(name):
            continue
        out = CENSUS / f"{name}.tsv"
        out.unlink(missing_ok=True)
        p = mem.BY_NAME[name]
        where = p.project("node", js)
        mem.sh(js.gren() + ["make", p.module, "--output=program"], where, {**js.env(), "GENG_BIN": geng, "GENG_OWN_CENSUS": str(out)})
        print(f"{name}: {count(out)}", flush=True)
    if want("visiterm"):
        out = CENSUS / "visiterm.tsv"
        out.unlink(missing_ok=True)
        c = REPO / "vendor" / "gren-lang" / "compiler"
        subprocess.run(["node", str(c / "app"), "make", "Hot", f"--output={CENSUS / 'visiterm-probe'}"], cwd=VISITERM, env=native_env(geng, out), check=True)
        print(f"visiterm: {count(out)}", flush=True)
    suites = load("suites", REPO / "harness" / "suites.py")
    plain = suites.env
    for suite in suites.SUITES:
        if suite.kind == "beam" or not want(f"suite-{suite.name}"):
            continue
        out = CENSUS / f"suite-{suite.name}.tsv"
        out.unlink(missing_ok=True)
        suites.env = lambda report=None, out=out: {**plain(report), "GENG_BIN": geng, "GENG_OWN_CENSUS": str(out)}
        _, ok, lines, secs = suites.run_suite(suite, False)
        print(f"suite {suite.name}: {'ok' if ok else 'FAILED'} in {secs:.0f} s, {count(out)}", flush=True)
        if not ok:
            print("\n".join(lines[:10]))


def group(module: str) -> str:
    if module.startswith("app["):
        return module.split("]")[0] + "]"
    return module.partition(":")[0].rsplit("/", 1)[-1]


gs: dict = {}


def read():
    """Every line once: V by (module, def, root, path, kind), W by (module,
    def, where), with the programs that hold it."""
    vs, ws = {}, {}
    gs.clear()
    for f in sorted(CENSUS.glob("*.tsv")):
        program = f.stem
        for line in f.read_text().splitlines():
            parts = line.split("\t")
            if parts[0] == "V":
                _, module, d, root, path, kind, at, note = (parts + [""] * 8)[:8]
                key = (module if not module.startswith("app:") else f"app[{program}]:{module[4:]}", d, root, path, kind)
                vs.setdefault(key, (at, note, set()))[2].add(program)
            elif parts[0] == "G":
                _, module, d, dup, allv = (parts + [""] * 5)[:5]
                key = (module if not module.startswith("app:") else f"app[{program}]:{module[4:]}", d)
                gs[key] = (dup.split(), allv.split())
            elif parts[0] == "W":
                _, module, d, root, what, at, verdict = parts[:7]
                key = (module if not module.startswith("app:") else f"app[{program}]:{module[4:]}", d, at)
                ws.setdefault(key, (root, what, verdict, set()))[3].add(program)
    return vs, ws


def report(verbose: bool, kind: str | None) -> None:
    vs, ws = read()
    by_group = collections.defaultdict(collections.Counter)
    for (module, *_rest, k) in vs:
        by_group[group(module)][k] += 1
    kinds = sorted({k for c in by_group.values() for k in c})
    print("violations, each once, by tree and kind (to-many follows from a callee's)")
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
    if gs:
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
        for key, (at, note, programs) in sorted(vs.items()):
            if kind and key[4] != kind:
                continue
            module, d, root, path, k = key
            print(f"{k:<18} {module}.{d} {root}{'.' + path if path else ''}  {at}  {note}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("known")
    k.add_argument("geng")
    k.add_argument("--borrow", action="store_true", help="D925's borrow rule (GENG_OWN_BORROW=1), against known/expected-borrow.tsv")
    k.add_argument("--open", action="store_true", help="§OW8's open rules (GENG_OWN_OPEN=1), against known/expected-open.tsv")
    b = sub.add_parser("build")
    b.add_argument("geng")
    b.add_argument("--borrow", action="store_true", help="D925's borrow rule, into census-borrow/")
    b.add_argument("--open", action="store_true", help="§OW8's open rules, into census-open/")
    b.add_argument("--only", default="")
    r = sub.add_parser("report")
    r.add_argument("-v", action="store_true")
    r.add_argument("--kind")
    r.add_argument("--borrow", action="store_true", help="read census-borrow/")
    r.add_argument("--open", action="store_true", help="read census-open/")
    a = ap.parse_args()
    global CENSUS
    if a.cmd in ("build", "report") and a.open:
        CENSUS = HERE / "census-open"
        os.environ["GENG_OWN_BORROW"] = "1"
        os.environ["GENG_OWN_OPEN"] = "1"
    elif a.cmd in ("build", "report") and a.borrow:
        CENSUS = HERE / "census-borrow"
        os.environ["GENG_OWN_BORROW"] = "1"
    if a.cmd == "known":
        known(a.geng, a.borrow, a.open)
    elif a.cmd == "build":
        build(a.geng, set(filter(None, a.only.split(","))))
    else:
        report(a.v, a.kind)


if __name__ == "__main__":
    main()
