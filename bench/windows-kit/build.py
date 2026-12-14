#!/usr/bin/env python3
"""Build the kit for `m4-windows.md` §WN11 step 5: everything §WN9's list
needs, built on Linux, to run on a Windows machine with nothing but Python.

    devbox run -- bench/windows-kit/build.py [-j 8] [-f FILTER]

It builds every accept case `geng-c-windows` runs, as that target builds it
(`harness/run.py`), and the kit's own probes, and copies each `app.exe` with
the files the harness compares it to. It adds `String.toFloat`'s two
`strtod`s with their checker and the stack-exhaustion probe, all as
`bench/windows-survey/run.sh` builds them, and `harness/run.py` itself, whose
`run_accept` the Windows side calls, so a case is judged there by the same
code as here. The kit is `.harness-work/windows-kit/geng-windows-kit.zip`.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

OUT = REPO / ".harness-work" / "windows-kit"
KIT = OUT / "geng-windows-kit"
TOOLS = run.WINDOWS_TOOLS


def probe_cases() -> list[run.Case]:
    import json

    return [
        run.Case("accept", d.name, d, json.loads((d / "case.json").read_text()))
        for d in sorted((HERE / "probes").iterdir())
        if (d / "case.json").exists()
    ]


def build_one(target: run.Target, ws: run.Workspace, case: run.Case, dest: Path, timeout: int) -> str:
    """Builds `case` and copies it to `dest`. Answers "built", or why not."""
    missing = [f for f in case.requires if f not in target.features]
    if missing:
        return f"skip: requires {', '.join(missing)}"
    skipped = target.skipped(case)
    if skipped is not None:
        return f"skip: {skipped}"
    if case.packages or case.dependencies or case.application:
        ws = run.PackagesWorkspace(target, case)
    ws.stage(case)
    built = ws.compile(case.entry_module, "app", timeout)
    if built.proc.returncode != 0:
        unbuilt = target.unbuilt(built)
        if unbuilt is not None:
            return f"skip: {unbuilt}"
        return "FAIL: did not compile\n" + run.normalize(built.proc.stderr + "\n" + built.proc.stdout)
    dest.mkdir(parents=True)
    shutil.copy2(ws.dir / "app.exe", dest / "app.exe")
    for name in ("case.json", "expected.txt", "divergence.txt"):
        if (case.path / name).exists():
            shutil.copy2(case.path / name, dest / name)
    return "built"


def build_all(target: run.Target, cases: list[run.Case], into: Path, jobs: int, timeout: int) -> list[str]:
    workers = max(1, min(jobs, len(cases)))
    pool = [run.Workspace(target, i, OUT / "work") for i in range(workers)]
    free = list(pool)

    def work(case: run.Case) -> str:
        ws = free.pop()
        try:
            return build_one(target, ws, case, into / case.name, timeout)
        finally:
            free.append(ws)

    lines = []
    failed = False
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for case, said in zip(cases, ex.map(work, cases)):
            first = said.splitlines()[0]
            print(f"  {case.id}: {first}")
            if said.startswith("FAIL"):
                failed = True
                print(run.indent(said.split("\n", 1)[1]))
            lines.append(f"{case.name}\t{first}")
    if failed:
        sys.exit("a case did not compile; the kit is not made")
    return lines


def cc(args: list[str]) -> None:
    env = run.GengCWindows().env()
    env["PATH"] = f"{TOOLS / 'gcc' / 'bin'}:{env['PATH']}"
    subprocess.run(args, check=True, env=env)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-j", "--jobs", type=int, default=8)
    ap.add_argument("-f", "--filter", default="", help="only accept cases whose name holds this")
    ap.add_argument("--timeout", type=int, default=600)
    args = ap.parse_args()

    target = run.GengCWindows()
    why = target.available()
    if why:
        sys.exit(f"geng-c-windows cannot build: {why}")

    if KIT.exists():
        shutil.rmtree(KIT)
    KIT.mkdir(parents=True)

    cases = [c for c in run.load_cases(["accept"]) if args.filter in c.name]
    print(f"building {len(cases)} accept cases")
    listing = build_all(target, cases, KIT / "cases", args.jobs, args.timeout)
    (KIT / "cases" / "built.tsv").write_text("\n".join(listing) + "\n")

    print("building the probes")
    build_all(target, probe_cases(), KIT / "probes", args.jobs, args.timeout)

    ldflags = [f"-L{(TOOLS / 'mcf').resolve()}/lib", "-static"]
    print("building strtod's two parsers")
    float_dir = REPO / "bench" / "native-survey" / "float"
    (KIT / "strtod").mkdir()
    for variant, defines in (("mingw", ["-D__USE_MINGW_STRTOX=1"]), ("ucrt", [])):
        cc(["x86_64-w64-mingw32-gcc", "-std=c11", "-O2", *defines, "-o", str(KIT / "strtod" / f"parse-{variant}.exe"), str(float_dir / "parse.c"), *ldflags])
    shutil.copy2(float_dir / "parse_check.py", KIT / "strtod" / "parse_check.py")

    print("building the stack probe")
    boehm = REPO / "internal" / "c-backend" / "boehm"
    rt = REPO / "internal" / "c-backend" / "runtime"
    (KIT / "stack").mkdir()
    gc_obj = OUT / "gct-clang.o"
    cc(["x86_64-w64-mingw32-clang", "-c", "-O2", "-fPIC", "-fvisibility=hidden", "-I", str(boehm / "include" / "gc"), "-DGC_THREADS", "-o", str(gc_obj), str(boehm / "geng_gc.c")])
    cc(
        [
            "x86_64-w64-mingw32-clang", "-std=c11", "-O2",
            "-I", str(boehm / "include" / "gc"), "-I", str(boehm / "include"), "-I", str(rt), "-I", str(rt / "windows"),
            "-o", str(KIT / "stack" / "catch.exe"), str(REPO / "bench" / "windows-survey" / "catch.c"),
            str(rt / "geng.c"), str(rt / "geng_rt.c"), str(rt / "windows" / "geng_sys.c"), str(gc_obj), *ldflags,
        ]
    )

    (KIT / "harness").mkdir()
    shutil.copy2(REPO / "harness" / "run.py", KIT / "harness" / "run.py")
    shutil.copy2(HERE / "kit_run.py", KIT / "run.py")
    shutil.copy2(HERE / "README.md", KIT / "README.md")
    rev = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    (KIT / "built-from.txt").write_text(f"geng-lang {rev}{' with uncommitted changes' if dirty else ''}\n")

    zip_path = OUT / "geng-windows-kit.zip"
    zip_path.unlink(missing_ok=True)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(KIT.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(OUT))
    built = sum(1 for line in listing if line.endswith("\tbuilt"))
    print(f"\n{built} cases built; the kit is {zip_path} ({zip_path.stat().st_size // (1 << 20)} MiB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
