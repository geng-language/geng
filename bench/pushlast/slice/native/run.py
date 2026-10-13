#!/usr/bin/env python3
"""m3-pushlast.md §PL13: `Array` as a slice, natively, as a runtime prototype.

    ./run.py build [--only P,...]          build the programs, then their variants
    ./run.py variants [--only P,...]       compile the variants again from that C
    ./run.py time [--runs N] [--only P,...] [--columns C,...]
    ./run.py probe [--sizes N,...] [--series S,...]

`build` builds each program as `geng make` does, through a `GENG_CC` that
records the C compiler's command (bench/memory's way), and compiles the same
C twice more: `control`, the runtime as it is, and `slice`, the runtime with
`slice.patch` applied. The emitted C is the same bytes in all three: it reads
an array only through `geng_array_items`, `geng_array_length` and the
primitives, so the representation is the runtime's alone.

`time` runs each program under each column, holds every answer to `control`'s,
and prints the best of N by wall time with the driver's own clock, the peak
resident set and the nursery's statistics. `probe` runs the array-build probe
and `Shapes.geng`'s series at each size under both.
"""

import argparse
import importlib.util
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

spec = importlib.util.spec_from_file_location("memrun", REPO / "bench" / "memory" / "run.py")
memrun = importlib.util.module_from_spec(spec)
spec.loader.exec_module(memrun)

WORK = REPO / ".harness-work" / "pushlast-slice"
PATCH = HERE / "slice.patch"
VARIANTS = ["control", "slice"]
PROBE = REPO / "bench" / "sweep" / "probes" / "library" / "array-build" / "Probe.geng"


class Program(memrun.Program):
    def project(self, kind, target):
        where = WORK / self.name / kind
        shutil.rmtree(where, ignore_errors=True)
        shutil.copytree(self.source, where / "src")
        if self.native_main is not None:
            shutil.copyfile(self.native_main, where / "src" / "Main.geng")
        target.write_manifest(where, self.packages)
        return where


def probe_dir() -> Path:
    """The array-build probe beside `Shapes.geng`, under the sweep's `Main`."""
    src = WORK / "_probe-src"
    shutil.rmtree(src, ignore_errors=True)
    src.mkdir(parents=True)
    shutil.copyfile(PROBE, src / "Probe.geng")
    shutil.copyfile(HERE / "src" / "Shapes.geng", src / "Shapes.geng")
    shutil.copyfile(HERE / "src" / "Main.geng", src / "Main.geng")
    return src


PROGRAMS = {p.name: Program(p.name, p.source, p.module, p.native_main, None, p.packages, p.args, p.env, p.out) for p in memrun.PROGRAMS if p.name in ("self", "fmt")}
PROGRAMS["probe"] = Program("probe", None)
for p in PROGRAMS.values():
    p.env = {k: v.replace(str(memrun.WORK), str(WORK)) for k, v in p.env.items()}


def sh(cmd, cwd, env=None):
    done = subprocess.run(memrun.capped(cmd, "8G"), cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)} in {cwd}:\n{done.stdout}{done.stderr}")
    return done


def build_variant(p: Program, variant: str) -> None:
    args = (WORK / p.name / "cc.args").read_text().split("\0")[:-1]
    original = WORK / p.name / "native" / "program.native-build"
    where = WORK / p.name / "variants" / variant
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(original, where)
    if variant == "slice":
        done = subprocess.run(["patch", "-p1", "--no-backup-if-mismatch", "-i", str(PATCH)], cwd=where, capture_output=True, text=True)
        if done.returncode != 0:
            sys.exit(f"!! slice.patch does not apply:\n{done.stdout}{done.stderr}")
    new, skip = [], False
    for a in args:
        if skip:
            new.append(str(where / "program"))
            skip = False
        elif a == "-o":
            new.append(a)
            skip = True
        elif a == "program.native-build" or a.startswith("program.native-build/"):
            new.append(str(where) + a[len("program.native-build") :])
        elif a.startswith("-ffile-prefix-map="):
            continue
        else:
            new.append(a)
    sh([str(run.devbox_bin() / "clang"), *new], where, {**os.environ, **run.c_env()})


def build(only: list[str]) -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    native = run.TARGETS["geng-c"]
    for name in only:
        p = PROGRAMS[name]
        if name == "probe":
            p.source = probe_dir()
        log = WORK / p.name / "cc.args"
        where = p.project("native", native)
        env = memrun.native_env(log)
        if p.name == "self":
            stage = WORK / "self" / "stage"
            shutil.rmtree(stage, ignore_errors=True)
            sh(native.gren() + ["make", "Main"], where, {**env, "GENG_STAGE_WRITE": f"passed:{stage}"})
        sh(native.gren() + ["make", p.module, "--output=program", "--debug-info"], where, env)
        for v in VARIANTS:
            build_variant(p, v)
        print(f"built {p.name}", flush=True)


def command(p: Program, column: str, extra: list[str]) -> tuple[list[str], dict[str, str]]:
    variant, _, nursery = column.partition("@")
    out = WORK / p.name / f"out-{column}"
    env = {**os.environ, **{k: v.replace("{out}", str(out)) for k, v in p.env.items()}}
    if nursery:
        env["GENG_NURSERY"] = nursery
    cmd = [str(WORK / p.name / "variants" / variant / "program")]
    return cmd + [a.replace("{out}", str(out)) for a in p.args] + extra, env


def measure(p: Program, column: str, extra=(), stats: Path | None = None, cap="8G") -> dict:
    cmd, env = command(p, column, list(extra))
    if stats is not None:
        stats.unlink(missing_ok=True)
        env["GENG_NURSERY_STATS"] = str(stats)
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
        "faults": int(faults),
    }


def time_all(only: list[str], columns: list[str], runs: int) -> None:
    for name in only:
        p = PROGRAMS[name]
        want = measure(p, "control")["answer"]
        print(f"\n{p.name}   (best of {runs} by wall time)")
        print(f"{'':<14}{'inner s':>8}{'wall s':>8}{'user s':>8}{'sys s':>8}{'RSS MB':>8}{'minors':>8}{'prom MB':>9}{'large MB':>9}")
        for c in columns:
            stats = WORK / p.name / f"stats-{c}"
            results = []
            for _ in range(runs):
                r = measure(p, c, stats=stats)
                if "exited" in r:
                    print(f"{c:<14}  exited {r['exited']}: {r['err'].decode(errors='replace')}", flush=True)
                    break
                if r["answer"] != want:
                    sys.exit(f"!! {p.name} {c}'s answer is not control's")
                results.append(r)
            if not results:
                continue
            b = min(results, key=lambda r: r["wall"])
            s = memrun.read_stats(stats)
            minors = f"{s['minors']:>8}{s['promoted_bytes'] / 1e6:>9.0f}{s.get('large_bytes', 0) / 1e6:>9.0f}" if "minors" in s else ""
            print(f"{c:<14}{b['inner'] if b['inner'] is not None else float('nan'):>8.2f}{b['wall']:>8.2f}{b['user']:>8.2f}{b['sys']:>8.2f}{b['rss']:>8.0f}{minors}", flush=True)


SERIES = ["builder", "rec", "fold", "concat", "concat2", "indexed", "read", "record", "result", "local", "dict", "string", "front", "escape",
          "s:walk", "s:drop", "s:poppush", "s:two", "s:twoLate", "s:small", "s:sum", "s:list", "s:listsum"]


def probe(sizes: list[int], series: list[str], limit: float) -> None:
    p = PROGRAMS["probe"]
    p.args = []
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
            same = "same" if len(answers) == 1 else "DIFFER " + " / ".join(a.decode() for a in answers)
            print(f"{s:<12}{n:>9}" + "".join(row) + f"  {same}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("what", choices=["build", "variants", "time", "probe"])
    parser.add_argument("--only", default="self,fmt,probe")
    parser.add_argument("--columns", default="control,slice")
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--sizes", default="16000,64000,256000,1024000")
    parser.add_argument("--series", default=",".join(SERIES))
    parser.add_argument("--limit", type=float, default=20.0, help="stop a series' variant past this many seconds")
    args = parser.parse_args()
    only = args.only.split(",")
    if args.what == "build":
        build(only)
    elif args.what == "variants":
        for name in only:
            for v in VARIANTS:
                build_variant(PROGRAMS[name], v)
    elif args.what == "time":
        time_all([o for o in only if o != "probe"], args.columns.split(","), args.runs)
    else:
        probe([int(n) for n in args.sizes.split(",")], args.series.split(","), args.limit)
    return 0


if __name__ == "__main__":
    sys.exit(main())
