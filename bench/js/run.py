#!/usr/bin/env python3
"""docs/m4-self-host.md §SH14: the JavaScript backend ported to Geng, against
the Haskell's, over the corpus (Dnene188).

    ./run.py [--jobs N] [--keep] [--optimize] [--driver node|native|both] [--only KIND/NAME ...] [--stage DIR ...]

1. **Stage.** Every accept case is built by the tree's compiler for node with
   `GENG_STAGE_WRITE=passed:` naming a directory of the case's own, then
   built again from that directory (`GENG_STAGE_READ`), which emits the
   JavaScript and, under `GENG_DUMP_LINK_ORDER`, the link order. Both builds
   read the same files the Geng side will, so a difference is the backend's.
2. **Order.** `node/Main.geng` reads each stage directory, links it with
   `Geng.Core.Link`, and writes `linkOrder` a name a line. It has to be the
   Haskell's, byte for byte; a difference is printed as the case and the
   first line that differs, and the run exits 1.

3. **Files.** Each stage is emitted again for each variant, into a directory
   of its own with what the build asked for dumped (`GENG_DUMP_JS_REQUEST`):
   for node, the bare `.js`, a Node script with a source map, and a
   simulation where every effect it reaches has one; for `corpus/browser`,
   as `harness/browser.py` builds it, the page with a source map and the
   script a page loads. The driver writes each with `Geng.Js.Program.emit`,
   which has to be the Haskell's file byte for byte (§SH15, §SH16); the
   first byte that differs is printed.

`--optimize` stages and checks `--optimize` builds, in a directory of their
own, so both modes' stages can be kept. `--keep` reuses the stages of an
earlier run, for work on the Geng side only.
`--driver` picks the Geng side: `node/Main.geng` on node (the default, and
the `js` gate's), `native/Main.geng` built natively under clang, or both
(§SH18).
`--stage DIR` checks only the given stage directories, each with an
`order.txt` and the variant directories beside it. Every build and run is in an 8 GB
scope.
"""

import argparse
import concurrent.futures
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
# The oracle is the compiler binary, which only this asks for (m4-self-host.md
# §SH78).
os.environ["GENG_FRONT"] = "binary"
sys.path.insert(0, str(REPO / "harness"))
import run  # noqa: E402

WORK = REPO / ".harness-work" / "bench-js"
STAGES = WORK / "stages"
OUT = WORK / "out"
PACKAGES = {
    "github.com/geng-language/core-wire": run.WIRE_PKG,
    "github.com/geng-language/js-backend": REPO / "internal" / "js-backend",
}


def capped(cmd: list[str]) -> list[str]:
    return ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=8G", "-p", "MemorySwapMax=0", *cmd]


def sh(cmd: list[str], cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess:
    done = subprocess.run(capped(cmd), cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        sys.exit(f"!! {' '.join(cmd)} in {cwd}:\n{done.stdout}{done.stderr}")
    return done


# STAGE


# Each variant is the stage emitted once more: its directory, the file the
# build writes in it, and the flags that ask for it. The first writes the
# link order too.
NODE_VARIANTS = [
    ("bare", "out.js", []),
    ("node-map", "app", ["--sourcemaps"]),
    ("sim", "out.js", ["--simulate"]),
]
BROWSER_VARIANTS = [
    ("html-map", "index.html", ["--sourcemaps"]),
    ("script", "main.js", []),
]


def variants(where: Path, emit, table) -> str:
    """Each variant from the stage at `where`, with its request dumped; a
    simulation the build refuses for an extern with no simulation is left out.
    `emit(output, flags, env)` runs one build."""
    for i, (name, output, flags) in enumerate(table):
        d = where / name
        d.mkdir()
        env = {"GENG_STAGE_READ": f"passed:{where}", "GENG_DUMP_JS_REQUEST": str(d / "request"), "GENG_JS_BACKEND": "binary"}
        if i == 0:
            env["GENG_DUMP_LINK_ORDER"] = str(where / "order.txt")
        proc = emit(str(d / output), flags, env)
        if proc.returncode != 0:
            text = proc.stdout + proc.stderr
            if name == "sim" and "EXTERN HAS NO SIMULATION" in text:
                shutil.rmtree(d)
                continue
            return f"{where}: {name} did not build from the stage:\n{text}"
        (d / "output.txt").write_text(output)
    return ""


def stage(jobs: int, only: list[str]) -> None:
    shutil.rmtree(STAGES, ignore_errors=True)
    home = WORK / "home"
    shutil.rmtree(home, ignore_errors=True)
    os.environ["GENG_HOME"] = str(run.geng_home(home))
    run.WORK = WORK / "corpus"
    target = run.TARGETS["geng-hs"]
    cases = [
        c
        for c in run.load_cases(["accept"])
        if (not only or c.id in only) and all(f in target.features for f in c.requires)
    ]
    workers = max(1, min(jobs, len(cases)))
    pool = [run.Workspace(target, i, root=WORK / "corpus") for i in range(workers)]
    free = list(pool)

    def one(case: run.Case) -> str:
        ws = free.pop()
        try:
            here = run.PackagesWorkspace(target, case) if case.packages or case.dependencies or case.application else ws
            here.stage(case)
            where = STAGES / case.kind / case.name
            where.mkdir(parents=True)
            base = case.meta.get("build-env") or {}
            try:
                built = here.compile(case.entry_module, str(where / "out.js"), 600, {**base, "GENG_STAGE_WRITE": f"passed:{where}"})
                if built.proc.returncode != 0:
                    shutil.rmtree(where)
                    return ""
                (where / "out.js").unlink(missing_ok=True)

                def emit(output: str, flags: list[str], env: dict[str, str]) -> subprocess.CompletedProcess:
                    return here.sh(target.compile_cmd(case.entry_module, output) + flags, 600, {**base, **env})

                return variants(where, emit, NODE_VARIANTS)
            except subprocess.TimeoutExpired:
                return f"{case.id}: timed out"
        finally:
            free.append(ws)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        problems = [p for p in ex.map(one, cases) if p]
    problems += stage_browser(jobs, only)
    for p in problems:
        print(f"!! {p}")
    print(f"staged {len(stage_dirs())} cases")


def stage_browser(jobs: int, only: list[str]) -> list[str]:
    """`corpus/browser`'s cases, staged as `harness/browser.py` builds them:
    the page with a source map and the script a page loads."""
    import browser

    cases = sorted(p for p in (REPO / "corpus" / "browser").iterdir() if (p / "src").is_dir() and (not only or f"browser/{p.name}" in only))
    env = {**browser.env(), "GENG_HOME": os.environ["GENG_HOME"]}
    app = REPO / "compiler" / "app-node"

    def one(case: Path) -> str:
        project = WORK / "browser" / case.name
        shutil.rmtree(project, ignore_errors=True)
        project.mkdir(parents=True)
        shutil.copytree(case / "src", project / "src")
        (project / "geng.toml").write_text(browser.MANIFEST)
        where = STAGES / "browser" / case.name
        where.mkdir(parents=True)
        optimize = ["--optimize"] if run.OPTIMIZE else []

        def emit(output: str, flags: list[str], extra: dict[str, str]) -> subprocess.CompletedProcess:
            return subprocess.run(
                capped(["node", str(app), "make", "Main", f"--output={output}", *flags, *optimize]),
                cwd=project,
                env={**env, **extra},
                capture_output=True,
                text=True,
                timeout=600,
            )

        staged = emit(str(where / "index.html"), [], {"GENG_STAGE_WRITE": f"passed:{where}"})
        if staged.returncode != 0:
            shutil.rmtree(where)
            return ""
        return variants(where, emit, BROWSER_VARIANTS)

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        return [p for p in ex.map(one, cases) if p]


def stage_dirs() -> list[Path]:
    return sorted(p.parent for p in STAGES.rglob("order.txt"))


# THE DRIVER


def project(name: str, driver: str, target: run.Target) -> Path:
    where = WORK / name
    shutil.rmtree(where, ignore_errors=True)
    (where / "src").mkdir(parents=True)
    shutil.copyfile(HERE / driver / "Main.geng", where / "src" / "Main.geng")
    target.write_manifest(where, PACKAGES)
    return where


def native_env(cc: str) -> dict[str, str]:
    native = run.TARGETS["geng-c"]
    env = {**native.env(), "GENG_CC": str(run.devbox_bin() / cc), "GENG_CFLAGS": ""}
    env.pop("GENG_MONO_STRICT", None)
    return env


def build(drivers: list[str]) -> dict[str, list[str]]:
    """Each driver built: `node/Main.geng` for node, and `native/Main.geng`
    natively under clang (§SH18)."""
    os.environ.pop("GENG_HOME", None)
    cmds = {}
    if "node" in drivers:
        js = run.TARGETS["geng-hs"]
        node = project("node", "node", js)
        sh(js.gren() + ["make", "Main", "--output=js"], node, js.env())
        # The stack D645's worker gives the compiler's pure work on node: the
        # backend recurses once for each level of the Core it reads.
        cmds["node"] = [
            "sh",
            "-c",
            f'ulimit -s 1048576 && exec "{run.devbox_bin() / "node"}" --stack-size=1000000 --max-old-space-size=16384 "{node / "js"}"',
        ]
    if "native" in drivers:
        native = run.TARGETS["geng-c"]
        where = project("native", "native", native)
        sh(native.gren() + ["make", "Main", "--output=js"], where, native_env("clang"))
        cmds["native"] = [str(where / "js")]
    return cmds


# COMPARE


def first_difference(a: Path, b: Path) -> str:
    left = a.read_text().splitlines()
    right = b.read_text().splitlines()
    for i, (x, y) in enumerate(zip(left, right)):
        if x != y:
            return f"line {i + 1}: haskell {x!r}, geng {y!r}"
    return f"haskell has {len(left)} lines, geng {len(right)}"


def first_byte_difference(a: bytes, b: bytes) -> str:
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            line = a.count(b"\n", 0, i) + 1
            lo = max(0, i - 60)
            return f"byte {i} (line {line}): haskell {a[lo:i + 60]!r}, geng {b[lo:i + 60]!r}"
    return f"haskell has {len(a)} bytes, geng {len(b)}"


def check(driver: str, cmd: list[str], dirs: list[Path]) -> tuple[list[str], list[str], int]:
    """The order, and each variant's file, from the driver against the
    Haskell's; and how many files were compared."""

    def one(source: Path) -> tuple[str, list[str], int]:
        out = OUT / driver / (source.relative_to(STAGES) if source.is_relative_to(STAGES) else Path(source.name))
        out.mkdir(parents=True, exist_ok=True)
        ordered = ""
        emitted = []
        asked = sorted(d for d in source.iterdir() if (d / "request").is_dir())
        if not asked:
            return f"{source}: no variant with a request beside it", [], 0
        for i, d in enumerate(asked):
            output = (d / "output.txt").read_text().strip()
            (out / d.name).mkdir(exist_ok=True)
            env = {
                **os.environ,
                "JS_IN": str(source),
                "JS_ORDER": str(out / "order.txt"),
                "JS_OUT": str(out / d.name / output),
                "JS_REQUEST": str(d / "request"),
            }
            done = subprocess.run(capped(cmd), env=env, capture_output=True, text=True)
            if done.returncode != 0:
                emitted.append(f"{d}: the driver failed:\n{done.stdout}{done.stderr}")
                continue
            if i == 0 and (source / "order.txt").read_bytes() != (out / "order.txt").read_bytes():
                ordered = f"{source}: {first_difference(source / 'order.txt', out / 'order.txt')}"
            haskell = (d / output).read_bytes()
            geng = (out / d.name / output).read_bytes()
            if haskell != geng:
                emitted.append(f"{d}: {first_byte_difference(haskell, geng)}")
        return ordered, emitted, len(asked)

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(one, dirs))
    return [o for o, _, _ in results if o], [e for _, es, _ in results for e in es], sum(n for _, _, n in results)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 4)
    parser.add_argument("--keep", action="store_true")
    parser.add_argument("--only", nargs="*", default=[])
    parser.add_argument("--stage", nargs="*", default=[])
    parser.add_argument("--optimize", action="store_true")
    parser.add_argument("--driver", choices=["node", "native", "both"], default="node")
    args = parser.parse_args()
    if args.optimize:
        global STAGES, OUT
        run.OPTIMIZE = True
        STAGES = WORK / "stages-optimize"
        OUT = WORK / "out-optimize"

    if args.stage:
        dirs = [Path(d).resolve() for d in args.stage]
    else:
        if not args.keep:
            stage(args.jobs, args.only)
        dirs = stage_dirs()
    failed = False
    for driver, cmd in build(["node", "native"] if args.driver == "both" else [args.driver]).items():
        ordered, emitted, files = check(driver, cmd, dirs)
        for d in ordered:
            print(f"!! {driver} order: {d}")
        for d in emitted:
            print(f"!! {driver} js: {d}")
        print(f"{driver} order: {len(dirs) - len(ordered)} of {len(dirs)} the same")
        print(f"{driver} files: {files - len(emitted)} of {files} the same")
        failed = failed or bool(ordered or emitted)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
