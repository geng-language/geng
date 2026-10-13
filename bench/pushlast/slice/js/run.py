#!/usr/bin/env python3
"""m3-pushlast.md §PL14: `Array` as a slice on JavaScript, as a backend prototype.

    ./run.py build --variant control|slice [--only P,...]
    ./run.py time [--runs N] [--only P,...]
    ./run.py probe [--sizes N,...] [--series S,...] [--limit SECONDS]

Unlike native's (`../native`), the JavaScript slice is the backend's: the
emitted code calls `_Arr_len`, `_Arr_get`, `_Arr_append` and the rest where it
used a JS array's own `length`, index and methods. So each program is built
twice, by two builds of the fork: `control` by the fork as it is, `slice` by
the fork with `slice-js.patch` applied (`git apply` it in
`vendor/gren-lang/compiler`, `devbox run build`, `build --variant slice`,
then take it back out and rebuild, and `build --variant control`). `build`
refuses a variant whose output does not say which it is.

The programs are `../native`'s: `self` and `fmt` on node, as `bench/memory`
builds their node drivers (`self` reads the stage `../native/run.py build`
wrote), and the probe under a node `Main`. Every answer is held to
`control`'s.
"""

import argparse
import importlib.util
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

spec = importlib.util.spec_from_file_location("nativerun", HERE.parent / "native" / "run.py")
nativerun = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nativerun)
memrun = nativerun.memrun

WORK = nativerun.WORK / "js"
VARIANTS = ["control", "slice"]

PROGRAMS = {
    p.name: memrun.Program(p.name, p.source, p.module, None, p.node_main, p.packages, p.args, p.env, p.out)
    for p in memrun.PROGRAMS
    if p.name in ("self", "fmt")
}
for p in PROGRAMS.values():
    p.env = {k: v.replace(str(memrun.WORK), str(nativerun.WORK)) for k, v in p.env.items()}
PROGRAMS["probe"] = memrun.Program("probe", None)


def probe_dir() -> Path:
    src = WORK / "_probe-src"
    shutil.rmtree(src, ignore_errors=True)
    src.mkdir(parents=True)
    shutil.copyfile(nativerun.PROBE, src / "Probe.geng")
    native = HERE.parent / "native" / "src"
    shutil.copyfile(native / "Shapes.geng", src / "Shapes.geng")
    main = (native / "Main.geng").read_text().replace("import Os.Env\n", "import Node\n").replace("Os.Env.getEnvironment", "Node.getEnvironment")
    (src / "Main.geng").write_text(main)
    return src


def build(variant: str, only: list[str]) -> None:
    js = run.TARGETS["geng-hs"]
    for name in only:
        p = PROGRAMS[name]
        if name == "probe":
            p.source = probe_dir()
        where = WORK / name / variant
        shutil.rmtree(where, ignore_errors=True)
        shutil.copytree(p.source, where / "src")
        if p.node_main is not None:
            shutil.copyfile(p.node_main, where / "src" / "Main.geng")
        js.write_manifest(where, p.packages)
        nativerun.sh(js.gren() + ["make", p.module, "--output=program"], where, js.env())
        has = "function _Slice(" in (where / "program").read_text()
        if has != (variant == "slice"):
            sys.exit(f"!! {name}: the {variant} build {'has' if has else 'lacks'} _Slice; is the fork built with the patch it should be?")
        print(f"built {name} {variant}", flush=True)


def command(p, column, extra):
    out = WORK / p.name / f"out-{column}"
    env = {**os.environ, **{k: v.replace("{out}", str(out)) for k, v in p.env.items()}}
    cmd = [str(run.devbox_bin() / "node"), str(WORK / p.name / column / "program")]
    return cmd + [a.replace("{out}", str(out)) for a in p.args] + list(extra), env


def measure(p, column, extra=(), cap="8G"):
    import re
    import subprocess

    cmd, env = command(p, column, extra)
    done = subprocess.run([sys.executable, "-c", memrun.PROBE, *memrun.capped(cmd, cap)], cwd=REPO, env=env, capture_output=True)
    head, _, rest = done.stderr.partition(b"\n")
    wall, user, system, rss, faults, code = head.split()
    if int(code) != 0:
        return {"exited": int(code), "err": rest[-400:]}
    answer = done.stdout + rest
    if p.out:
        answer += (WORK / p.name / f"out-{column}").read_bytes()
    inner = re.search(rb"(?:compile|format) (\d+) ms", answer)
    return {
        "inner": int(inner.group(1)) / 1000 if inner else None,
        "answer": re.sub(rb"\d+ ms", b"N ms", answer),
        "wall": float(wall),
        "user": float(user),
        "sys": float(system),
        "rss": int(rss) / 1024,
    }


def time_all(only, runs):
    for name in only:
        p = PROGRAMS[name]
        want = measure(p, "control")["answer"]
        print(f"\n{name} on node   (best of {runs} by wall time)")
        print(f"{'':<10}{'inner s':>8}{'wall s':>8}{'user s':>8}{'sys s':>8}{'RSS MB':>8}")
        for c in VARIANTS:
            results = []
            for _ in range(runs):
                r = measure(p, c)
                if "exited" in r:
                    print(f"{c:<10}  exited {r['exited']}: {r['err'].decode(errors='replace')}", flush=True)
                    break
                if r["answer"] != want:
                    sys.exit(f"!! {name} {c}'s answer is not control's")
                results.append(r)
            if results:
                b = min(results, key=lambda r: r["wall"])
                inner = b["inner"] if b["inner"] is not None else float("nan")
                print(f"{c:<10}{inner:>8.2f}{b['wall']:>8.2f}{b['user']:>8.2f}{b['sys']:>8.2f}{b['rss']:>8.0f}", flush=True)


def probe(sizes, series, limit):
    p = PROGRAMS["probe"]
    print(f"{'series':<12}{'size':>9}" + "".join(f"{v + ' s':>11}{v + ' MB':>10}" for v in VARIANTS) + "  answer")
    for s in series:
        stopped = set()
        for n in sizes:
            row, answers = [], set()
            for v in VARIANTS:
                if v in stopped:
                    row.append(f"{'—':>11}{'':>10}")
                    continue
                r = measure(p, v, ["@sweep", s, str(n)], cap="16G")
                if "exited" in r:
                    row.append(f"{'exit ' + str(r['exited']):>11}{'':>10}")
                    stopped.add(v)
                    continue
                answers.add(r["answer"].strip())
                row.append(f"{r['wall']:>11.3f}{r['rss']:>10.0f}")
                if r["wall"] > limit:
                    stopped.add(v)
            same = "same" if len(answers) == 1 else ("" if not answers else "DIFFER " + " / ".join(a.decode() for a in answers))
            print(f"{s:<12}{n:>9}" + "".join(row) + f"  {same}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("what", choices=["build", "time", "probe"])
    parser.add_argument("--variant", choices=VARIANTS)
    parser.add_argument("--only", default="self,fmt,probe")
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--sizes", default="16000,64000,256000,1024000,4096000")
    parser.add_argument("--series", default=",".join(nativerun.SERIES))
    parser.add_argument("--limit", type=float, default=5.0)
    args = parser.parse_args()
    only = args.only.split(",")
    if args.what == "build":
        if not args.variant:
            sys.exit("build needs --variant")
        WORK.mkdir(parents=True, exist_ok=True)
        build(args.variant, only)
    elif args.what == "time":
        time_all([o for o in only if o != "probe"], args.runs)
    else:
        probe([int(n) for n in args.sizes.split(",")], args.series.split(","), args.limit)
    return 0


if __name__ == "__main__":
    sys.exit(main())
