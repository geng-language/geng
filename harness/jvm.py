#!/usr/bin/env python3
"""The JVM backend's check: the native gate's programs through `internal/jvm-backend`.

    ./harness/jvm.py [-f pattern] [--java HOME] [--d8 R8.jar]

`harness/native/`'s programs are pure and each has one answer, authored and not
captured, so they need no scheduler and are the first thing a backend can run
(`docs/m6-jvm.md` §JV8 step 1). For each: its Core as `geng make` stages it for
`native`, the class files `harness/jvm-backend` writes from that, a JAR of them
and the runtime, and the JVM run on it with every class verified, the runtime's
included. The answer must be the authored one.

`--d8` also hands each JAR to Android's D8 at API 26, which must take it with no
warning. The JAR of `r8` that `bench/jvm/survey/run.sh` fetches is used when it
is there.

It is not one of `gates.py`'s: a JDK is not in devbox yet. JAVA21, or `--java`,
names one; otherwise it is nixpkgs' `jdk21`.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
WORK = REPO / ".harness-work" / "jvm"
PACKAGE = REPO / "internal" / "jvm-backend"
R8 = REPO / ".harness-work" / "jvm-survey" / "dl" / "r8.jar"

sys.path.insert(0, str(HERE))
import native  # noqa: E402
import run  # noqa: E402

# A program that is about native's own memory still has an answer to give here.
CAP = ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=4G", "-p", "MemorySwapMax=0"]


# Programs that do not run yet, each by what its failure says and why.
KNOWN: dict[str, str] = {}


def java_home(given: str | None) -> Path:
    if given or os.environ.get("JAVA21"):
        return Path(given or os.environ["JAVA21"])
    found = subprocess.run(
        ["nix", "--extra-experimental-features", "nix-command flakes", "build", "--no-link", "--print-out-paths", "nixpkgs#jdk21"],
        capture_output=True,
        text=True,
    )
    if found.returncode != 0:
        raise SystemExit("no JDK: set JAVA21 to one's home\n" + found.stderr)
    return Path(found.stdout.strip())


def build_driver() -> Path:
    project = WORK / "driver"
    target = run.TARGETS["geng-hs"]
    shutil.rmtree(project, ignore_errors=True)
    (project / "src").mkdir(parents=True)
    target.write_manifest(
        project,
        {
            "github.com/geng-language/jvm-backend": PACKAGE,
            "github.com/geng-language/c-backend": run.C_PKG,
            "github.com/geng-language/core-wire": run.WIRE_PKG,
        },
    )
    shutil.copyfile(HERE / "jvm-backend" / "Main.geng", project / "src" / "Main.geng")
    made = native.sh(target.compile_cmd("Main", "app"), project, target.env())
    if made.returncode != 0:
        raise SystemExit("the JVM backend's driver does not build:\n" + made.stdout + made.stderr)
    return project / "app"


def build_runtime(java: Path, name: str = "runtime", instead: Path | None = None) -> Path:
    """The runtime's classes, with one source `instead` of its own of that name."""
    out = WORK / name
    sources = {f.name: f for f in sorted(PACKAGE.glob("runtime/geng/*.java"))}
    if instead:
        sources[instead.name] = instead
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    made = native.sh([str(java / "bin/javac"), "--release", "21", "-Xlint:all", "-Werror", "-d", str(out), *map(str, sources.values())], out, dict(os.environ))
    if made.returncode != 0:
        raise SystemExit("the runtime does not compile:\n" + made.stdout + made.stderr)
    return out


def model(java: Path, runtime: Path) -> str | None:
    """`harness/jvm-runtime/Model.java`: strings and arrays, which share storage, against copies."""
    out = WORK / "model"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    made = native.sh([str(java / "bin/javac"), "--release", "21", "-cp", str(runtime), "-d", str(out), str(HERE / "jvm-runtime" / "Model.java")], out, dict(os.environ))
    if made.returncode != 0:
        return made.stderr
    ran = native.sh([*CAP, str(java / "bin/java"), "-cp", f"{out}{os.pathsep}{runtime}", "geng.Model"], out, dict(os.environ), 120)
    return None if ran.returncode == 0 and ran.stdout.strip() == "ok" else ran.stdout + "\n".join(ran.stderr.splitlines()[:6])


def jar(path: Path, roots: list[Path]) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\nMain-Class: geng.Main\n\n")
        for root in roots:
            for file in sorted(root.rglob("*.class")):
                z.write(file, str(file.relative_to(root)))


def build(driver: Path, runtime: Path, program: native.Program) -> tuple[Path | None, str]:
    """The program's JAR and what the driver said, or none and why."""
    target = run.TARGETS["geng-c"]
    out = WORK / program.name
    shutil.rmtree(out, ignore_errors=True)
    native.stage(target, program, out / "stage")
    env = {**target.env(), "GENG_STAGE_WRITE": f"passed:{run.STAGE_DIR}/passed"}
    made = native.sh(target.compile_cmd("Main", "app"), out / "stage", env)
    if made.returncode != 0:
        return None, "the front end failed:\n" + native.indent(made.stdout + made.stderr)
    wrote = native.sh([str(run.devbox_bin() / "node"), "--stack-size=50000", str(driver), str(out / "stage" / run.STAGE_DIR / "passed"), str(out / "classes"), f"--root={program.module}.answer"], out, env)
    if wrote.returncode != 0:
        return None, "the JVM backend failed:\n" + native.indent(wrote.stdout + wrote.stderr)
    jar(out / "app.jar", [out / "classes", runtime])
    return out / "app.jar", wrote.stdout


def check(driver: Path, runtime: Path, java: Path, r8: Path | None, program: native.Program) -> tuple[str | None, str]:
    path, said = build(driver, runtime, program)
    if path is None:
        return said, ""
    ran = native.sh([*CAP, str(java / "bin/java"), "-Xverify:all", "-jar", str(path)], WORK, dict(os.environ), 120)
    # Deprecated since JDK 13, and still what verifies the runtime's classes.
    errors = "\n".join(l for l in ran.stderr.splitlines() if "-Xverify" not in l and "BytecodeVerification" not in l)
    if program.name in KNOWN:
        if ran.returncode == 1 and errors.startswith(KNOWN[program.name]):
            return None, "KNOWN: " + KNOWN[program.name]
        return "it is in KNOWN and no longer fails that way: take it out, or say how it fails now", ""
    if ran.returncode != 0 or errors:
        return f"the JVM exited {ran.returncode}:\n" + native.indent("\n".join(errors.splitlines()[:12])), ""
    if ran.stdout.strip() != program.expected:
        return f"the JVM said {ran.stdout.strip()!r}, and the authored value is {program.expected!r}", ""
    if r8:
        dex = path.parent / "dex"
        dex.mkdir()
        took = native.sh([str(java / "bin/java"), "-cp", str(r8), "com.android.tools.r8.D8", "--min-api", "26", "--lib", str(java), "--output", str(dex), str(path)], WORK, dict(os.environ))
        if took.returncode != 0 or took.stderr.strip():
            return "D8 did not take it cleanly:\n" + native.indent("\n".join(took.stderr.splitlines()[:12])), ""
    long = [l for l in said.splitlines() if l]
    return None, f"{path.stat().st_size} bytes" + (f", {len(long)} methods past 8,000 bytes: {'; '.join(long)}" if long else "")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("-f", "--filter")
    parser.add_argument("--java")
    parser.add_argument("--d8", type=Path, default=R8 if R8.exists() else None)
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    java = java_home(args.java)
    programs = native.collect(args.filter)
    with ThreadPoolExecutor(6) as pool:
        runtime = pool.submit(build_runtime, java)
        driver = build_driver()
        shared = pool.submit(lambda: model(java, runtime.result()))
        results = list(pool.map(lambda p: check(driver, runtime.result(), java, args.d8, p), programs))
    broken = shared.result()
    print("FAIL  model\n" + native.indent(broken) if broken else "ok    model")
    failed = 0
    known = sum(note.startswith("KNOWN") for _, note in results)
    for program, (why, note) in zip(programs, results):
        failed += why is not None
        print(f"{'FAIL ' if why else 'known' if note.startswith('KNOWN') else 'ok   '} {program.name}  {note}" + (f"\n{native.indent(why)}" if why else ""))
    print(f"{len(programs) - failed - known}/{len(programs)} on the JVM, {known} known not to be" + (", and through D8" if args.d8 else ""))
    return 1 if failed or broken or not programs else 0


if __name__ == "__main__":
    sys.exit(main())
