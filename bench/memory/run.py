#!/usr/bin/env python3
"""D525's memory survey (docs/m3-memory.md): the same programs natively under
several memory managers, and on node.

    ./run.py build                      build every program, natively and on node
    ./run.py variants [--variants V,...]  compile the variants again from that C
    ./run.py time [--runs N] [--only P,...] [--variants V,...]
    ./run.py census [--only P,...] [--every BYTES]

`build` compiles each program as `geng make` does, through a `GENG_CC` that
records the C compiler's command, and then compiles the same C again once per
variant of `runtime/mem.c`, with a copy of the runtime's `geng.c` whose
allocator is renamed so that `mem.c`'s stands in front of it:

    boehm    today's runtime, rebuilt this way: the control
    gen      Boehm's generational mode on dirty bits the program reports
             (manual VDB), not page protection
    bump     an arena never collected, the allocation inline: the ceiling
    bumph    the same, with a header word on every object
    census   Boehm with a collection every `--every` bytes, and about one
             allocation in 1,024 followed to its death

`time` runs each program under each variant, and on node, and before timing
holds every answer to node's. The columns are the wall time, the user and
system CPU, the peak resident set, and for the native variants what the
program allocated. `m4` is `boehm` with `GC_MARKERS=4` in the environment,
`nogc` with `GC_DONT_GC=1`. Every run is in a memory scope.

`census` runs the census variant and prints, for each program, the size
histogram and what a nursery of each size would promote.
"""

import argparse
import os
import re
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

WORK = REPO / ".harness-work" / "bench-memory"
RUNTIME = HERE / "runtime"
VARIANTS = ["boehm", "gen", "bump", "bumph", "census"]
# `unique` is built only when MEM_VARIANTS names it, with bench/unique's patch
# applied to the runtime and embedded first (bench/unique/README.md).
# Columns `time` knows: a built variant, or one of them with an environment.
COLUMNS = {
    "boehm": ("boehm", {}),
    "m4": ("boehm", {"GC_MARKERS": "4"}),
    "gen": ("gen", {}),
    "gen-m4": ("gen", {"GC_MARKERS": "4"}),
    "nogc": ("boehm", {"GC_DONT_GC": "1"}),
    "bump": ("bump", {}),
    "bumph": ("bumph", {}),
    # The arena faulted in before the program starts: its own clock then
    # leaves out the kernel's zeroing (self and fmt report one).
    "bump-pre": ("bump", {"GENG_MEM_POPULATE": str(8 << 30)}),
}
# The program as `geng make` made it, with the nursery (D561), at its default
# budget and others (GENG_NURSERY).
STOCK = {
    "stock": {},
    "n1m": {"GENG_NURSERY": str(1 << 20)},
    "n16m": {"GENG_NURSERY": str(16 << 20)},
    "n64m": {"GENG_NURSERY": str(64 << 20)},
}
CAP = "20G"


class Program:
    """A program: where its source is, which module, how to run it, and what
    of its output must be node's."""

    def __init__(self, name, source, module="Main", native=None, node=None, packages=None, args=None, env=None, out=None):
        self.name = name
        self.source = source
        self.module = module
        self.native_main = native
        self.node_main = node
        self.packages = packages or {}
        self.args = args or []
        self.env = env or {}
        # A file the program writes, which is compared too; `{out}` in args
        # or env names it.
        self.out = out

    def project(self, kind: str, target: run.Target) -> Path:
        where = WORK / self.name / kind
        shutil.rmtree(where, ignore_errors=True)
        shutil.copytree(self.source, where / "src")
        main = self.native_main if kind == "native" else self.node_main
        if main is not None:
            shutil.copyfile(main, where / "src" / "Main.geng")
        target.write_manifest(where, self.packages)
        return where


SELF = REPO / "bench" / "native-self"
FMT = REPO / "bench" / "native-fmt"
LANG = REPO / "bench" / "js-languages" / "geng" / "src"

PROGRAMS = [
    Program("map_sum", LANG, "MapSum"),
    Program("word_count", LANG, "WordCount"),
    Program("cache", HERE / "src", "Cache"),
    Program("seen", HERE / "src", "Seen"),
    Program("undo", HERE / "src", "Undo"),
    Program("records", HERE / "src", "Records"),
    Program("cycle-kept", HERE / "src", "CycleKept"),
    Program("cycle-free", HERE / "src", "CycleFree"),
    Program(
        "self",
        SELF / "src",
        native=SELF / "native" / "Main.geng",
        node=SELF / "node" / "Main.geng",
        packages={"github.com/geng-language/c-backend": run.C_PKG, "github.com/geng-language/core-wire": run.WIRE_PKG},
        env={"SELF_IN": str(WORK / "self" / "stage"), "SELF_OUT": "{out}"},
        out="self.c",
    ),
    Program(
        "fmt",
        FMT / "src",
        native=FMT / "native" / "Main.geng",
        node=FMT / "node" / "Main.geng",
        packages={
            "github.com/geng-language/compiler-common": REPO / "vendor" / "gren-lang" / "compiler-common",
            "github.com/gilramir/gren-format-lib": REPO / "vendor" / "gilramir" / "gren-format-lib",
        },
        args=["vendor/gren-lang/core/src", "vendor/gren-lang/compiler/src"],
    ),
]
BY_NAME = {p.name: p for p in PROGRAMS}


def capped(cmd: list[str], cap: str = CAP) -> list[str]:
    return ["systemd-run", "--user", "--scope", "-q", "-p", f"MemoryMax={cap}", "-p", "MemorySwapMax=0", *cmd]


def sh(cmd: list[str], cwd: Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    done = subprocess.run(capped(cmd, "6G"), cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)} in {cwd}:\n{done.stdout}{done.stderr}")
    return done


def native_env(log: Path) -> dict[str, str]:
    native = run.TARGETS["geng-c"]
    wrapper = WORK / "cc-log"
    wrapper.write_text(f'#!/bin/sh\nprintf "%s\\0" "$@" > "$GENG_CC_LOG"\nexec {run.devbox_bin() / "clang"} "$@"\n')
    wrapper.chmod(0o755)
    env = {**native.env(), "GENG_CC": str(wrapper), "GENG_CFLAGS": "", "GENG_CC_LOG": str(log)}
    env.pop("GENG_MONO_STRICT")
    return env


def patched_runtime(source: str) -> str:
    """`geng.c` with its allocator renamed and `mem.c`'s hook before GC_INIT."""
    for old, new in (
        ("void *geng_alloc(size_t bytes, geng_header header) {", "void *geng_boehm_alloc(size_t bytes, geng_header header) {"),
        ("void *geng_alloc_atomic(size_t bytes, geng_header header) {", "void *geng_boehm_alloc_atomic(size_t bytes, geng_header header) {"),
        # geng_main's, not the library start's (D616), which sets a stack bottom first.
        (
            "    GC_set_all_interior_pointers(0);\n    GC_INIT();",
            "    GC_set_all_interior_pointers(0);\n    geng_mem_before_init();\n    GC_INIT();",
        ),
    ):
        if source.count(old) != 1:
            sys.exit(f"!! geng.c no longer has one {old!r}")
        source = source.replace(old, new)
    return "void geng_mem_before_init(void);\n" + source


def build_variant(p: Program, args: list[str], variant: str) -> Path:
    """The program's C compiled again with `mem.c`'s variant in front of the
    allocator."""
    original = WORK / p.name / "native" / "program.native-build"
    relative = "program.native-build"
    where = WORK / p.name / "variants" / variant
    shutil.rmtree(where, ignore_errors=True)
    shutil.copytree(original, where)
    if variant != "unique":
        (where / "geng.c").write_text(patched_runtime((original / "geng.c").read_text()))
    new = []
    skip = False
    for a in args:
        if skip:
            new.append(str(where / "program"))
            skip = False
        elif a == "-o":
            new.append(a)
            skip = True
        elif a == "-g":
            continue
        elif a == relative or a.startswith(relative + "/"):
            new.append(str(where) + a[len(relative) :])
        elif a.startswith("-ffile-prefix-map="):
            continue
        else:
            new.append(a)
    define = f"-DGENG_MEM_{variant.upper()}"
    # The variants stand in front of Boehm as the runtime was before the
    # nursery, which `boehm` is.
    extra = [define, "-DGENG_NO_NURSERY", "-include", str(RUNTIME / "bump.h"), str(RUNTIME / "mem.c")]
    if variant == "unique":
        # m4-unique.md's ceiling, every builder write taken to be through the
        # only handle. Since D976 that is the runtime, and this the stock
        # program; kept so that §UQ3's column can be built again.
        extra = []
    sh([str(run.devbox_bin() / "clang"), *extra, *new], where, {**os.environ, **run.c_env()})
    return where / "program"


def build(only: list[str]) -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    native = run.TARGETS["geng-c"]
    js = run.TARGETS["geng-hs"]
    for p in PROGRAMS:
        if p.name not in only:
            continue
        log = WORK / p.name / "cc.args"
        where = p.project("native", native)
        if p.name == "self":
            stage = WORK / "self" / "stage"
            shutil.rmtree(stage, ignore_errors=True)
            sh(native.gren() + ["make", "Main"], where, {**native_env(log), "GENG_STAGE_WRITE": f"passed:{stage}"})
        sh(native.gren() + ["make", p.module, "--output=program", "--debug-info"], where, native_env(log))
        args = log.read_text().split("\0")[:-1]
        for v in os.environ.get("MEM_VARIANTS", ",".join(VARIANTS)).split(","):
            build_variant(p, args, v)
        node = p.project("node", js)
        sh(js.gren() + ["make", p.module, "--output=program"], node, js.env())
        print(f"built {p.name}", flush=True)


def rebuild(only: list[str], variants: list[str]) -> None:
    """The variants again from the C `build` left, for a change to mem.c."""
    for p in PROGRAMS:
        if p.name in only:
            args = (WORK / p.name / "cc.args").read_text().split("\0")[:-1]
            for v in variants:
                build_variant(p, args, v)


def command(p: Program, column: str) -> tuple[list[str], dict[str, str]]:
    if column in STOCK:
        cmd = [str(WORK / p.name / "native" / "program")]
        extra = STOCK[column]
    elif column == "node":
        cmd = [str(run.devbox_bin() / "node"), str(WORK / p.name / "node" / "program")]
        extra = {}
    elif column.startswith("node-"):
        # A variant of the JavaScript, as transient/patch.py writes them.
        cmd = [str(run.devbox_bin() / "node"), str(WORK / p.name / "node-variants" / column[5:] / "program")]
        extra = {}
    else:
        variant, extra = COLUMNS[column] if column in COLUMNS else (column, {})
        cmd = [str(WORK / p.name / "variants" / variant / "program")]
    out = WORK / p.name / f"out-{column}"
    env = {**os.environ, **extra, **{k: v.replace("{out}", str(out)) for k, v in p.env.items()}}
    return cmd + [a.replace("{out}", str(out)) for a in p.args], env


PROBE = """
import resource, subprocess, sys, time
start = time.perf_counter()
done = subprocess.run(sys.argv[1:], capture_output=True)
wall = time.perf_counter() - start
u = resource.getrusage(resource.RUSAGE_CHILDREN)
sys.stdout.buffer.write(done.stdout)
sys.stderr.write(f"{wall} {u.ru_utime} {u.ru_stime} {u.ru_maxrss} {u.ru_minflt} {done.returncode}\\n")
sys.stderr.buffer.write(done.stderr)
"""


def measure(p: Program, column: str, stats: Path | None = None) -> dict:
    cmd, env = command(p, column)
    if stats is not None:
        env["GENG_MEM_STATS"] = str(stats)
        env["GENG_NURSERY_STATS"] = str(stats)
    done = subprocess.run([sys.executable, "-c", PROBE, *capped(cmd)], cwd=REPO, env=env, capture_output=True)
    head, _, rest = done.stderr.partition(b"\n")
    wall, user, system, rss, faults, code = head.split()
    if int(code) != 0:
        return {"exited": int(code)}
    answer = done.stdout + rest
    if p.out:
        answer += (WORK / p.name / f"out-{column}").read_bytes()
    # What a driver times by its own clock, after it has read its input.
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


def read_stats(path: Path) -> dict[str, int]:
    found = {}
    if path.exists():
        for line in path.read_text().splitlines():
            parts = line.split()
            if len(parts) == 2:
                found[parts[0]] = int(parts[1])
    return found


def time_all(only: list[str], columns: list[str], runs: int) -> None:
    for p in PROGRAMS:
        if p.name not in only:
            continue
        want = measure(p, "node")["answer"]
        print(f"\n{p.name}   (best of {runs} by wall time)")
        print(f"{'':<8}{'inner s':>8}{'wall s':>8}{'user s':>8}{'sys s':>8}{'RSS MB':>8}{'faults':>10}{'alloc MB':>10}{'GCs':>6}{'minors':>8}{'prom MB':>9}")
        for c in columns:
            stats = WORK / p.name / f"stats-{c}"
            results = []
            for _ in range(runs):
                r = measure(p, c, stats)
                if "exited" in r:
                    break
                if r["answer"] != want:
                    sys.exit(f"!! {p.name} {c}'s answer is not node's")
                results.append(r)
            if not results:
                print(f"{c:<8}  exited {r['exited']}", flush=True)
                continue
            b = min(results, key=lambda r: r["wall"])
            s = read_stats(stats) if c != "node" else {}
            used = s.get("arena_bytes", s.get("allocated_bytes"))
            alloc = f"{used / 1e6:>10.0f}" if used is not None else f"{'':>10}"
            gcs = f"{s['collections']:>6}" if "collections" in s and c not in ("nogc",) else f"{'':>6}"
            minors = f"{s['minors']:>8}{s['promoted_bytes'] / 1e6:>9.0f}" if "minors" in s else ""
            print(
                f"{c:<8}{b['inner'] if b['inner'] is not None else float('nan'):>8.2f}{b['wall']:>8.2f}{b['user']:>8.2f}{b['sys']:>8.2f}{b['rss']:>8.0f}{b['faults']:>10}{alloc}{gcs}{minors}",
                flush=True,
            )


SAMPLE = struct.Struct("<QQII")
NURSERIES = [256 << 10, 1 << 20, 4 << 20, 16 << 20, 64 << 20]


def census(only: list[str], every: int) -> None:
    for p in PROGRAMS:
        if p.name not in only:
            continue
        stats = WORK / p.name / "stats-census"
        samples = WORK / p.name / "samples-census"
        cmd, env = command(p, "census")
        sites = WORK / p.name / "sites-census"
        env.update(
            {
                "GENG_MEM_STATS": str(stats),
                "GENG_MEM_SAMPLES": str(samples),
                "GENG_MEM_EVERY": str(every),
                "GENG_MEM_SITES": str(sites),
            }
        )
        start = time.perf_counter()
        done = subprocess.run(capped(cmd), cwd=REPO, env=env, capture_output=True)
        if done.returncode != 0:
            sys.exit(f"!! {p.name} census exited {done.returncode}: {done.stderr[-2000:]!r}")
        took = time.perf_counter() - start
        report(p.name, stats, samples, every, took)
        report_sites(Path(cmd[0]), sites)


def report_sites(program: Path, sites: Path) -> None:
    """Allocation by the function that made it, and by module."""
    import bisect

    symbols = []
    for line in subprocess.run(["nm", "-n", "--defined-only", str(program)], capture_output=True, text=True).stdout.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[1] in "tT":
            symbols.append((int(parts[0], 16), parts[2]))
    starts = [a for a, _ in symbols]
    where = dict((n, a) for a, n in symbols)
    lines = sites.read_text().splitlines()
    shift = int(lines[0].split()[1], 16) - where["geng_alloc"]
    by_function: dict[str, list[int]] = {}
    for line in lines[1:]:
        at, count, size = line.split()
        i = bisect.bisect_right(starts, int(at, 16) - shift) - 1
        name = symbols[i][1] if i >= 0 else "?"
        row = by_function.setdefault(name, [0, 0])
        row[0] += int(count)
        row[1] += int(size)
    total = sum(r[1] for r in by_function.values())

    def module(name: str) -> str:
        found = re.match(r"g_(.+?)__(.+?)__", name)
        if not found:
            return "runtime: " + name
        package = found.group(1).replace("_", ".")
        return f"{package}.{found.group(2).replace('__', '.')}"

    by_module: dict[str, int] = {}
    for name, (_, size) in by_function.items():
        by_module[module(name)] = by_module.get(module(name), 0) + size
    print("  bytes by module: " + ", ".join(f"{m} {b / total:.0%}" for m, b in sorted(by_module.items(), key=lambda x: -x[1])[:10]))
    print("  bytes by function:")
    for name, (count, size) in sorted(by_function.items(), key=lambda x: -x[1][1])[:12]:
        print(f"    {size / total:>5.1%}  {count:>12,}  {name}")


def report(name: str, stats: Path, samples: Path, every: int, took: float) -> None:
    lines = stats.read_text().splitlines()
    totals = read_stats(stats)
    sizes = [tuple(int(x) for x in l.split()[1:]) for l in lines if l.startswith("size ")]
    end = totals["end_bytes"]
    data = samples.read_bytes()
    rows = [SAMPLE.unpack_from(data, i) for i in range(0, len(data), SAMPLE.size)]
    count = len(rows)
    total = sum(r[2] for r in rows)
    print(f"\n{name}: {totals['allocated_count']:,} allocations, {totals['allocated_bytes'] / 1e6:,.0f} MB, "
          f"{totals['collections']} collections (one every {every / 2**20:g} MiB), {took:.1f} s; {count:,} sampled")
    by_count = sorted(sizes, key=lambda s: -s[1])[:8]
    print("  sizes by count: " + ", ".join(f"{s[0] if s[0] < 256 else '256+'} B {s[1] / totals['allocated_count']:.0%}" for s in by_count))
    atomic = sum(r[2] for r in rows if r[3])
    print(f"  atomic: {atomic / total:.0%} of sampled bytes")
    alive_end = sum(r[2] for r in rows if r[1] == 2**64 - 1)
    print(f"  alive at exit: {alive_end / total:.1%} of sampled bytes")
    # An object survives a nursery of size S when it is still alive at the
    # first boundary, a multiple of S, after its birth. Its death is seen at
    # the first collection after it, so it is known only to within the
    # census's interval, and is taken as anywhere in that interval alike.
    print(f"  {'nursery':>10}{'survive':>9}{'promoted MB':>13}{'minors':>8}")

    def survives(r, s):
        boundary = (r[0] // s + 1) * s
        return min(1.0, max(0.0, (r[1] - boundary) / every))

    for s in NURSERIES:
        survived = sum(r[2] * survives(r, s) for r in rows)
        scale = totals["allocated_bytes"] / total if total else 0
        print(f"  {s / 2**20:>9g}M{survived / total:>9.1%}{survived * scale / 1e6:>13.0f}{end // s:>8}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=["build", "variants", "time", "census"])
    parser.add_argument("--variants", default=",".join(VARIANTS), help="for `variants`: which to build again")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--only", help="comma-separated programs, of " + ", ".join(BY_NAME))
    parser.add_argument("--columns", default="node,stock,boehm,m4,gen,nogc,bump,bumph")
    parser.add_argument("--every", type=int, default=1 << 20)
    args = parser.parse_args()
    only = args.only.split(",") if args.only else list(BY_NAME)
    if args.what == "build":
        build(only)
    elif args.what == "variants":
        rebuild(only, args.variants.split(","))
    elif args.what == "time":
        time_all(only, args.columns.split(","), args.runs)
    else:
        census(only, args.every)
    return 0


if __name__ == "__main__":
    sys.exit(main())
