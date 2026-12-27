#!/usr/bin/env python3
"""docs/m4-self-host.md §SH19: the Core passes ported to Geng, against the
binary's, one pass at a time (Dnene191).

    ./run.py [--jobs N] [--keep] [--targets T ...] [--passes P ...] [--only KIND/NAME ...] [--front-end]

1. **Stage.** Every accept case is built for node (`geng-hs`), natively
   (`geng-c`) and for the BEAM (`geng-beam`) with
   `GENG_STAGE_WRITE=front:`, which writes the front end's Core and stops.
   `--front-end` stages `compiler/`'s own program too, for node.
2. **The binary's chain.** From each stage the binary writes `none` (the
   modules erased, no pass), and then each pass of the target's list in the
   order `Core/Pass.hs` runs them, each read from the one before it
   (`GENG_STAGE_READ=front:`, `GENG_CORE_PASSES=<the pass>`,
   `GENG_STAGE_WRITE=passed:`). A pass run alone on the stage before it
   writes the bytes the whole list writes (§SH19), so each step of the chain
   is that pass's own input and output. A step counts once its `done` is
   written; one the binary fails is removed. `GENG_CORE_LINT=1` throughout
   the corpus; not for the front end, whose `float` Lint refuses (§SH20).
3. **The Geng side.** `node/Main.geng` runs each pass named in `--passes`
   (default: those in Geng) on the binary's stage before it, and every file
   it writes has to be the binary's byte for byte; the first module that
   differs is printed, and the run exits 1.

`--keep` reuses the stages and the chain of an earlier run, for work on the
Geng side only; the chain is extended to a pass it does not have yet. Every
build and run is in an 8 GB scope.

`--reports R ...` checks what the passes report too (§SH23): for each step
checked, the binary runs the pass again from the step before with each
report's variable set, into `reports/` beside the step, and the Geng side
writes its own; each file has to be the binary's byte for byte, a file not
written counting as an empty one. `GENG_DUMP_PASSED` is a directory, and its
`.core` files are compared.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
# The oracle is the compiler binary, which only this asks for (m4-self-host.md
# §SH78).
os.environ["GENG_FRONT"] = "binary"
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

WORK = REPO / ".harness-work" / "bench-passes"
PACKAGES = {
    "github.com/geng-language/core-wire": run.WIRE_PKG,
    "github.com/geng-language/passes": REPO / "internal" / "passes",
}

# Core/Pass.hs's defaults for each target the corpus builds, in the order
# `runAccounted` runs them, which puts `tailcall` before `case` (§SH20).
LISTS = {
    "geng-hs": ["specialize", "foldspec", "transient", "arraypop", "inlinematch", "float", "floatin", "mutual", "tailcall", "case", "inplace"],
    "geng-c": ["specialize", "foldspec", "transient", "arraypop", "mono", "inline", "float", "floatin", "mutual", "tailcall", "case", "inplace", "drop", "appends"],
    "geng-beam": ["specialize", "foldspec", "inline", "float", "floatin", "mutual", "tailcall", "case"],
}  # fmt: skip
# Passes no default list names, each checked beside the chain from the step
# named: `arraytr` runs only where `GENG_CORE_PASSES` asks for it, which is
# how the corpus holds it on node (§SH21).
SIDES = {"geng-hs": [("arraytr", "transient")]}
# Written in a step of the chain once the binary has written it whole.
DONE = "done"
# The reports in Geng, by the variable that asks the binary for each, in the
# groups the binary is run with. The censuses are a run of their own: the quad
# report has the binary run specialize, foldspec and transient again over a
# run's input (`Core/Pass.hs`'s `inPlace`), and with a census asked too those
# write it a second time.
GROUPS = [
    ["GENG_DUMP_PASSED", "GENG_INLINE_REPORT", "GENG_QUAD_REPORT", "GENG_INPLACE_REPORT", "GENG_DROP_REPORT", "GENG_APPEND_REPORT"],
    ["GENG_FOLDSPEC_CENSUS", "GENG_TRANSIENT_CENSUS", "GENG_ARRAYTR_CENSUS", "GENG_FLOATIN_CENSUS"],
]
REPORTS = [r for g in GROUPS for r in g]
# What the binary writes beside a step when the reports are asked for.
REPORTED = "reported"
# The passes in Geng so far.
PORTED = ["none", "specialize", "foldspec", "transient", "arraytr", "arraypop", "mono", "inline", "inlinematch", "float", "floatin", "mutual", "tailcall", "case", "inplace", "drop", "appends"]


def capped(cmd: list[str]) -> list[str]:
    return ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=8G", "-p", "MemorySwapMax=0", *cmd]


def sh(cmd: list[str], cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess:
    done = subprocess.run(capped(cmd), cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)} in {cwd}:\n{done.stdout}{done.stderr}")
    return done


def chain(target: str) -> list[str]:
    return ["none", *LISTS[target]]


def sides_of(target: str, passes: list[str]) -> list[tuple[str, str]]:
    return [(name, after) for name, after in SIDES.get(target, []) if name in passes]


def reach(target: str, passes: list[str]) -> int:
    """How far the chain is written: to the last pass asked for, or the step a
    side pass asked for reads."""
    steps = chain(target)
    return max([steps.index(p) for p in passes if p in steps] + [steps.index(a) for _, a in sides_of(target, passes)], default=0)


def side_steps(where: Path, steps: list[str], sides: list[tuple[str, str]], run_one) -> str | None:
    """Each side pass the binary has not written yet, from its step's output;
    the first failure's message, or None."""
    for name, after in sides:
        out = where / "hs" / f"side-{name}"
        if (out / DONE).exists():
            continue
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        failure = run_one(name, where / "hs" / f"{steps.index(after):02}-{after}", out)
        if failure is not None:
            shutil.rmtree(out)
            return f"{name}:\n{failure}"
        (out / DONE).write_text("")
    return None


def report_env(out: Path, reports: list[str]) -> dict[str, str]:
    return {name: str(out / name) for name in reports}


def reported(where: Path, steps: list[str], passes: list[str], reports: list[str], run_one) -> str | None:
    """The binary's reports for each step of `passes` it has not written them
    for, from the step before, its stage thrown away; the first failure's
    message, or None."""
    if not reports:
        return None
    for i, name in enumerate(steps):
        after = where / "hs" / f"{i:02}-{name}"
        if name not in passes or not (after / DONE).exists():
            continue
        out = after / "reports"
        if (out / REPORTED).exists() and set(reports) <= set((out / REPORTED).read_text().split()):
            continue
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)
        before = where / "front" if i == 0 else where / "hs" / f"{i - 1:02}-{steps[i - 1]}"
        failure = None
        for group in GROUPS:
            asked = [r for r in reports if r in group]
            if not asked or failure is not None:
                continue
            scratch = out / "stage"
            scratch.mkdir()
            failure = run_one(name, before, scratch, report_env(out, asked))
            shutil.rmtree(scratch, ignore_errors=True)
        if failure is not None:
            shutil.rmtree(out)
            return f"{name}'s reports:\n{failure}"
        (out / REPORTED).write_text("\n".join(reports) + "\n")
    return None


# STAGE AND CHAIN


def stage_and_chain(target_name: str, jobs: int, only: list[str], keep: bool, upto: int, sides: list[tuple[str, str]], passes: list[str], reports: list[str]) -> list[Path]:
    """Each case's directory, its `front` staged and the chain written up to
    the `upto`th step; the cases that do not build for the target are left
    out."""
    root = WORK / target_name
    if not keep:
        shutil.rmtree(root, ignore_errors=True)
    home = WORK / "home"
    home.mkdir(parents=True, exist_ok=True)
    os.environ["GENG_HOME"] = str(run.geng_home(home))
    run.WORK = WORK / "corpus" / target_name
    target = run.TARGETS[target_name]
    cases = [c for c in run.load_cases(["accept"]) if (not only or c.id in only) and all(f in target.features for f in c.requires)]
    workers = max(1, min(jobs, len(cases)))
    pool = [run.Workspace(target, i, root=WORK / "corpus" / target_name) for i in range(workers)]
    free = list(pool)
    steps = chain(target_name)

    def one(case: run.Case) -> Path | None:
        where = root / case.kind / case.name
        if keep and (where / "skip").exists():
            return None
        ws = free.pop()
        try:
            here = run.PackagesWorkspace(target, case) if case.packages or case.dependencies or case.application else ws
            here.stage(case)
            base = {**(case.meta.get("build-env") or {}), "GENG_CORE_LINT": "1", "GENG_JS_BACKEND": "binary"}
            if not (where / "front" / DONE).exists():
                shutil.rmtree(where, ignore_errors=True)
                (where / "front").mkdir(parents=True)
                built = here.compile(case.entry_module, str(where / "unused"), 600, {**base, "GENG_STAGE_WRITE": f"front:{where / 'front'}"})
                if built.proc.returncode != 0 or not (where / "front" / "program.corepb").exists():
                    shutil.rmtree(where / "front")
                    (where / "skip").write_text(built.proc.stdout + built.proc.stderr)
                    return None
                (where / "front" / DONE).write_text("")
            before = where / "front"
            for i, name in enumerate(steps[: upto + 1]):
                after = where / "hs" / f"{i:02}-{name}"
                if not (after / DONE).exists():
                    shutil.rmtree(after, ignore_errors=True)
                    after.mkdir(parents=True)
                    env = {**base, "GENG_STAGE_READ": f"front:{before}", "GENG_STAGE_WRITE": f"passed:{after}", "GENG_CORE_PASSES": name}
                    done = here.sh(target.compile_cmd(case.entry_module, str(where / "unused")), 600, env)
                    if done.returncode != 0:
                        shutil.rmtree(after)
                        (where / "failed").write_text(f"{name}:\n{done.stdout}{done.stderr}")
                        return where
                    (after / DONE).write_text("")
                before = after

            def run_one(name: str, before: Path, out: Path, extra: dict[str, str] | None = None) -> str | None:
                env = {**base, "GENG_STAGE_READ": f"front:{before}", "GENG_STAGE_WRITE": f"passed:{out}", "GENG_CORE_PASSES": name, **(extra or {})}
                done = here.sh(target.compile_cmd(case.entry_module, str(where / "unused")), 600, env)
                return None if done.returncode == 0 else done.stdout + done.stderr

            failure = side_steps(where, steps, sides, run_one) or reported(where, steps[: upto + 1], passes, reports, run_one)
            if failure is not None:
                (where / "failed").write_text(failure)
            return where
        finally:
            free.append(ws)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        return [w for w in ex.map(one, cases) if w is not None]


QUAD_MANIFEST = """[application]
geng = "0.1.0 <= v"
runtime = "node"
source-directories = ["src"]

[dependencies]
"""


def stage_quad(upto: int, sides: list[tuple[str, str]], passes: list[str], reports: list[str]) -> list[Path]:
    """Each `corpus/quad/` case, built as `harness/quad.py` builds it, staged
    and chained as the front end is: the cases written for the quadratic shapes
    report, whose lines in the accept corpus are mostly the standard
    library's."""
    dirs = []
    for case in sorted((REPO / "corpus" / "quad").iterdir()):
        if not (case / "src").is_dir():
            continue
        app = WORK / "quad-apps" / case.name
        if not (app / "geng.toml").exists():
            shutil.rmtree(app, ignore_errors=True)
            shutil.copytree(case / "src", app / "src")
            (app / "geng.toml").write_text(QUAD_MANIFEST)
        dirs.append(stage_front_end(upto, sides, passes, reports, WORK / "quad" / case.name, app))
    return dirs


def stage_front_end(upto: int, sides: list[tuple[str, str]], passes: list[str], reports: list[str],
                    where: Path = WORK / "front-end", cwd: Path = REPO / "compiler") -> Path:  # fmt: skip
    """`compiler/`'s Main for node, staged and chained as a case is; or, given
    `where` and `cwd`, the application in `cwd`."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GENG_")}
    env.update({"PATH": f"{run.devbox_bin()}{os.pathsep}{env.get('PATH', '')}", "GENG_BIN": str(REPO / "compiler" / "geng"),
                "GENG_STD": str(REPO / "std"), "GENG_JS_BACKEND": "binary", "GENG_FRONT": "binary"})  # fmt: skip
    # No GENG_CORE_LINT here: the binary's own float breaks Lint's rule on
    # shadowing in two of the front end's definitions (§SH20).
    cmd = ["node", str(REPO / "compiler" / "app"), "make", "Main", f"--output={where / 'unused.js'}"]
    if not (where / "front" / DONE).exists():
        shutil.rmtree(where, ignore_errors=True)
        (where / "front").mkdir(parents=True)
        sh(cmd, cwd, {**env, "GENG_STAGE_WRITE": f"front:{where / 'front'}"})
        (where / "front" / DONE).write_text("")
    before = where / "front"
    for i, name in enumerate(chain("geng-hs")[: upto + 1]):
        after = where / "hs" / f"{i:02}-{name}"
        if not (after / DONE).exists():
            shutil.rmtree(after, ignore_errors=True)
            after.mkdir(parents=True)
            done = subprocess.run(capped(cmd), cwd=cwd, capture_output=True, text=True,
                                  env={**env, "GENG_STAGE_READ": f"front:{before}", "GENG_STAGE_WRITE": f"passed:{after}", "GENG_CORE_PASSES": name})  # fmt: skip
            if done.returncode != 0:
                shutil.rmtree(after)
                sys.exit(f"!! front end: the binary's {name} failed:\n{done.stdout[-3000:]}")
            (after / DONE).write_text("")
        before = after

    def run_one(name: str, before: Path, out: Path, extra: dict[str, str] | None = None) -> str | None:
        done = subprocess.run(capped(cmd), cwd=cwd, capture_output=True, text=True,
                              env={**env, "GENG_STAGE_READ": f"front:{before}", "GENG_STAGE_WRITE": f"passed:{out}", "GENG_CORE_PASSES": name, **(extra or {})})  # fmt: skip
        return None if done.returncode == 0 else done.stdout[-3000:]

    failure = side_steps(where, chain("geng-hs"), sides, run_one) or reported(where, chain("geng-hs")[: upto + 1], passes, reports, run_one)
    if failure is not None:
        sys.exit(f"!! front end: the binary's {failure}")
    return where


# THE DRIVER


def build() -> list[str]:
    js = run.TARGETS["geng-hs"]
    where = WORK / "driver"
    shutil.rmtree(where, ignore_errors=True)
    (where / "src").mkdir(parents=True)
    shutil.copyfile(HERE / "node" / "Main.geng", where / "src" / "Main.geng")
    js.write_manifest(where, PACKAGES)
    sh(js.gren() + ["make", "Main", "--output=passes"], where, {**js.env(), "GENG_JS_BACKEND": "binary"})
    # The stack D645's worker gives the compiler's pure work on node.
    return [
        "sh",
        "-c",
        f'ulimit -s 1048576 && exec "{run.devbox_bin() / "node"}" --stack-size=1000000 --max-old-space-size=16384 "{where / "passes"}"',
    ]


# COMPARE


def same_reports(want: Path, got: Path, reports: list[str]) -> str | None:
    """Where the Geng side's reports first differ from the binary's, or None.
    A file not written reads as an empty one."""
    for name in reports:
        w, g = want / "reports" / name, got / "reports" / name
        if name == "GENG_DUMP_PASSED":
            files = sorted({p.name for d in (w, g) if d.is_dir() for p in d.glob("*.core")})
            for f in files:
                wb = (w / f).read_bytes() if (w / f).exists() else b""
                gb = (g / f).read_bytes() if (g / f).exists() else b""
                if wb != gb:
                    return f"{name}/{f} is not the binary's ({len(wb)} bytes, Geng {len(gb)})"
        else:
            wb = w.read_bytes() if w.exists() else b""
            gb = g.read_bytes() if g.exists() else b""
            if wb != gb:
                return f"{name} is not the binary's ({len(wb)} bytes, Geng {len(gb)})"
    return None


def check(cmd: list[str], dirs: list[Path], steps_of, passes: list[str], times: bool, sides: list[tuple[str, str]], reports: list[str], lint: bool = True) -> tuple[list[str], int, dict[str, float]]:
    """Each pass of `passes` on each directory's chain, against the binary's
    next step; the problems, how many stages were compared, and each pass's
    total time in the passes, in milliseconds, when `times`."""
    totals: dict[str, float] = {}

    def one(where: Path) -> tuple[list[str], int, dict[str, float]]:
        steps = steps_of(where)
        lines, compared = [], []
        for i, name in enumerate(steps):
            if name not in passes:
                continue
            before = where / "front" if i == 0 else where / "hs" / f"{i - 1:02}-{steps[i - 1]}"
            want = where / "hs" / f"{i:02}-{name}"
            if not (want / DONE).exists() or not (before / DONE).exists():
                continue
            got = where / "geng" / f"{i:02}-{name}"
            shutil.rmtree(got, ignore_errors=True)
            held = (want / "reports" / REPORTED).read_text().split() if (want / "reports" / REPORTED).exists() else []
            asked = [r for r in reports if r in held]
            lines.append(f"{name}\t{before}\t{got}" + (f"\t{','.join(asked)}" if asked else ""))
            compared.append((name, want, got, asked))
        for name, after in sides:
            before = where / "hs" / f"{steps.index(after):02}-{after}"
            want = where / "hs" / f"side-{name}"
            if not (want / DONE).exists() or not (before / DONE).exists():
                continue
            got = where / "geng" / f"side-{name}"
            shutil.rmtree(got, ignore_errors=True)
            lines.append(f"{name}\t{before}\t{got}")
            compared.append((name, want, got, []))
        if not lines:
            return [], 0, {}
        jobs = where / "jobs.txt"
        jobs.write_text("\n".join(lines) + "\n")
        env = {**os.environ, "PASS_JOBS": str(jobs), **({"PASS_TIMES": "1"} if times else {}), **({"GENG_CORE_LINT": "1"} if lint else {})}
        done = subprocess.run(capped(cmd), env=env, capture_output=True, text=True)
        if done.returncode != 0:
            return [f"{where}: the driver failed:\n{done.stdout[-2000:]}{done.stderr[-2000:]}"], len(compared), {}
        spent: dict[str, float] = {}
        for line, (name, _, _, _) in zip(done.stdout.splitlines(), compared):
            if "passes " in line:
                spent[name] = spent.get(name, 0) + float(line.split("passes ")[1].split(",")[0])
        problems = []
        for name, want, got, asked in compared:
            for f in sorted(want.glob("*.corepb")):
                g = got / f.name
                if not g.exists():
                    problems.append(f"{got}: {f.name} not written")
                    break
                if f.read_bytes() != g.read_bytes():
                    problems.append(f"{got}: {f.name} is not the binary's ({f.stat().st_size} bytes, Geng {g.stat().st_size})")
                    break
            differs = same_reports(want, got, asked)
            if differs is not None:
                problems.append(f"{got}: {differs}")
        return problems, len(compared), spent

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(one, dirs))
    for _, _, spent in results:
        for k, v in spent.items():
            totals[k] = totals.get(k, 0) + v
    return [p for ps, _, _ in results for p in ps], sum(n for _, n, _ in results), totals


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 4)
    parser.add_argument("--keep", action="store_true")
    parser.add_argument("--targets", nargs="*", default=list(LISTS))
    parser.add_argument("--passes", nargs="*", default=PORTED)
    parser.add_argument("--only", nargs="*", default=[])
    parser.add_argument("--front-end", action="store_true")
    parser.add_argument("--quad", action="store_true", help="corpus/quad/'s cases too, for GENG_QUAD_REPORT")
    parser.add_argument("--times", action="store_true")
    parser.add_argument("--reports", nargs="*", default=[], help=f"the reports to check, of {REPORTS}")
    args = parser.parse_args()
    cmd = build()
    failed = False
    for t in args.targets:
        steps = chain(t)
        sides = sides_of(t, args.passes)
        start = time.monotonic()
        dirs = stage_and_chain(t, args.jobs, args.only, args.keep, reach(t, args.passes), sides, args.passes, args.reports)
        broken = [d for d in dirs if (d / "failed").exists()]
        for d in broken:
            print(f"!! {t}: the binary's chain stopped at {d}: {(d / 'failed').read_text()[:400]}")
        problems, compared, totals = check(cmd, dirs, lambda _w, s=steps: s, args.passes, args.times, sides, args.reports)
        for p in problems:
            print(f"!! {t}: {p}")
        print(f"{t}: {len(dirs)} cases, {compared - len(problems)} of {compared} stages the binary's ({time.monotonic() - start:.0f} s)")
        if args.times:
            print(f"{t}: Geng's time in each pass, over the corpus: " + ", ".join(f"{k} {v / 1000:.1f} s" for k, v in totals.items()))
        failed = failed or bool(problems or broken)
    if args.front_end:
        steps = chain("geng-hs")
        sides = sides_of("geng-hs", args.passes)
        where = stage_front_end(reach("geng-hs", args.passes), sides, args.passes, args.reports)
        problems, compared, totals = check(cmd, [where], lambda _w: steps, args.passes, True, sides, args.reports, lint=False)
        for p in problems:
            print(f"!! front end: {p}")
        print(f"front end: {compared - len(problems)} of {compared} stages the binary's; Geng's time in each pass: "
              + ", ".join(f"{k} {v / 1000:.2f} s" for k, v in totals.items()))  # fmt: skip
        failed = failed or bool(problems)
    if args.quad:
        steps = chain("geng-hs")
        dirs = stage_quad(reach("geng-hs", args.passes), sides_of("geng-hs", args.passes), args.passes, args.reports)
        problems, compared, _ = check(cmd, dirs, lambda _w: steps, args.passes, False, sides_of("geng-hs", args.passes), args.reports, lint=False)
        for p in problems:
            print(f"!! quad: {p}")
        print(f"quad: {len(dirs)} cases, {compared - len(problems)} of {compared} stages the binary's")
        failed = failed or bool(problems)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
