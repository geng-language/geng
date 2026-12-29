#!/usr/bin/env python3
"""The JVM backend's check (`docs/m6-jvm.md` §JV11 to §JV15).

    ./harness/jvm.py [-f pattern] [--java HOME] [--d8 R8.jar]

Four things, at once:

- the accept corpus, on `run.py`'s target `geng-jvm`;
- `harness/native/`'s programs, each pure with one authored answer;
- `harness/jvm-runtime/`'s, which hold the runtime where no program here
  reaches it: shared storage (Model), the primitives at every shape (Prims),
  the scheduler (Tasks);
- the primitives' types against native's, in `geng_prim.h`.

`--d8` then hands every JAR to Android's D8 at API 26, which must take it with
no warning. The JAR of `r8` that `bench/jvm/survey/run.sh` fetches is used when
it is there.

It is not one of `gates.py`'s: a JDK is not in devbox yet. JAVA21, or `--java`,
names one; otherwise it is nixpkgs' `jdk21`.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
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

sys.path.insert(0, str(HERE / "jvm-backend"))
from link import driving, jar  # noqa: E402

# A program that is about native's own memory still has an answer to give here.
CAP = ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=4G", "-p", "MemorySwapMax=0"]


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


def java_test(java: Path, name: str, path: list[Path], args: list[str]) -> subprocess.CompletedProcess:
    """One of `harness/jvm-runtime/`'s programs, compiled and run against `path`."""
    out = WORK / name.lower()
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    source = HERE / "jvm-runtime" / f"{name}.java"
    made = native.sh([str(java / "bin/javac"), "--release", "21", "-cp", os.pathsep.join(map(str, path)), "-d", str(out), str(source)], out, dict(os.environ))
    if made.returncode != 0:
        return made
    main = ("geng." if "\npackage geng;" in "\n" + source.read_text() else "") + name
    return native.sh([*CAP, str(java / "bin/java"), "-cp", os.pathsep.join(map(str, [out, *path])), main, *args], out, dict(os.environ), 120)


def held(java: Path, runtime: Path, name: str) -> str | None:
    """One of them that says ok when all it holds is so."""
    ran = java_test(java, name, [runtime], [])
    return None if ran.returncode == 0 and ran.stdout.strip() == "ok" else ran.stdout + "\n".join(ran.stderr.splitlines()[:6])


# What a C type of a primitive's is in Java.
IN_JAVA = {
    "void *": "Object", "geng_adapter *": "Object", "int8_t": "int", "uint8_t": "int", "int16_t": "int", "uint16_t": "int", "int32_t": "int", "uint32_t": "int",
    "int64_t": "long", "uint64_t": "long", "float": "float", "double": "double",
}
SHAPES = {"I1": "int", "I2": "int", "I4": "int", "U": "int", "I8": "long", "F4": "float", "F8": "double", "P": "Object"}


def signatures() -> str | None:
    """`geng/Rt`'s primitives take and answer what native's do, by shape.

    `Emit` names a method by the shapes `Low` has, so one declared otherwise is
    a `NoSuchMethodError`, in the first program that reaches it. A test's answer
    is Java's own `boolean`, and no program here reaches every primitive.
    """
    c = (REPO / "internal/c-backend/runtime/geng_prim.h").read_text().replace("\\\n", " ")
    native_ones: dict[str, tuple[str, list[str]]] = {}
    for answer, name, family, params in re.findall(r"([a-z_0-9]+\s*\*?|T )\s*geng_prim_(\w+?)(_##S)?\(([^()]*)\)\s*\{", c):
        types = [re.sub(r"\s*\w+$", "", p.strip()).replace("const ", "") for p in params.split(",") if p.strip() not in ("", "void")]
        for shape, java in SHAPES.items() if family else [("", "")]:
            to = lambda t: java if t.strip() == "T" else IN_JAVA.get(t.strip().replace("void*", "void *"), t.strip())  # noqa: E731
            native_ones[f"{name}_{shape}" if family else name] = (to(answer), [to(t) for t in types])
    rt = (PACKAGE / "runtime/geng/Rt.java").read_text()
    wrong, held_to = [], 0
    for answer, name, params in re.findall(r"public static (\w+) (\w+)\(([^()]*)\)", rt):
        if name not in native_ones:
            continue
        held_to += 1
        mine = [p.split()[0] for p in params.split(",") if p.strip()]
        want, takes = native_ones[name]
        if mine != takes or answer != want and not (answer == "boolean" and want == "int"):
            wrong.append(f"{name}: {answer} ({', '.join(mine)}), and native's is {want} ({', '.join(takes)})")
    if held_to < 200:
        wrong.append(f"only {held_to} of them were found in geng_prim.h: has its form changed?")
    return "\n".join(wrong) or None


def core_rows() -> str | None:
    """Each of `core`'s `java` rows is a public method of `geng/Core`, and each method that is one, a row (§JV20).

    `javac` checks a package's rows and not these, whose class the compiler
    carries, and one that is missing is a `NoSuchMethodError` where it is first called.
    """
    named = {m for f in (REPO / "std/core/src").rglob("*.geng") for m in re.findall(r'@extern(?:Pure)?\(java, "geng\.Core", "(\w+)"\)', f.read_text())}
    has = set(re.findall(r"^  public static \w+ (\w+)\(", (PACKAGE / "runtime/geng/Core.java").read_text(), re.M))
    # What the backend writes in place, and what it calls to.
    written = {"outboundOut", "inboundCheck", "migrateCheck"}
    opens = {m for m in has if m.startswith("handle_open_")}
    wrong = [f"core names {m}, and geng/Core has none" for m in sorted(named - has - written)] + [f"geng/Core has {m}, and no row of core's names it" for m in sorted(has - named - opens)]
    return "\n".join(wrong if len(named) >= 17 else [*wrong, f"only {len(named)} rows were found: has their form changed?"]) or None


def dex(java: Path, r8: Path, jars: list[Path]) -> dict[Path, str]:
    """What D8 says of each JAR, of those it does not take cleanly."""
    if not jars:
        return {}
    # Each has its own directory for what D8 writes.
    listed = WORK / "dexed"
    shutil.rmtree(listed, ignore_errors=True)
    copies = []
    for k, path in enumerate(jars):
        (listed / str(k)).mkdir(parents=True)
        copies.append(listed / str(k) / "app.jar")
        shutil.copyfile(path, copies[-1])
    ran = java_test(java, "Dex", [r8], [str(java), *map(str, copies)])
    said = ran.stdout.splitlines()
    if ran.returncode != 0 or len(said) != len(jars):
        return {jars[0]: "D8 did not run: " + ran.stderr[:1000]}
    return {path: line for path, line in zip(jars, said) if line != "ok"}


def build(driver: Path, runtime: Path, program: native.Program) -> tuple[Path | None, str]:
    """The program's JAR and what the driver said, or none and why."""
    target = run.TARGETS["geng-jvm"]
    out = WORK / program.name
    shutil.rmtree(out, ignore_errors=True)
    native.stage(target, program, out / "stage")
    env = {**target.env(), "GENG_STAGE_WRITE": f"passed:{run.STAGE_DIR}/passed"}
    made = native.sh(target.compile_cmd("Main", "app"), out / "stage", env)
    if made.returncode != 0:
        return None, "the front end failed:\n" + native.indent(made.stdout + made.stderr)
    wrote = native.sh(driving(run.devbox_bin() / "node", driver, str(out / "stage" / run.STAGE_DIR / "passed"), str(out / "classes"), f"--root={program.module}.answer"), out, env)
    if wrote.returncode != 0:
        return None, "the JVM backend failed:\n" + native.indent(wrote.stdout + wrote.stderr)
    jar(out / "app.jar", [out / "classes", runtime])
    return out / "app.jar", wrote.stdout


def check(driver: Path, runtime: Path, java: Path, program: native.Program) -> tuple[str | None, str]:
    path, said = build(driver, runtime, program)
    if path is None:
        return said, ""
    ran = native.sh([*CAP, str(java / "bin/java"), "-jar", str(path)], WORK, dict(os.environ), 120)
    errors = ran.stderr.strip()
    if ran.returncode != 0 or errors:
        return f"the JVM exited {ran.returncode}:\n" + native.indent("\n".join(errors.splitlines()[:12])), ""
    if run.normalize(ran.stdout).strip() != program.expected:
        return "the JVM's answer is not the authored one:\n" + native.indent(f"{ran.stdout.strip()!r}, and it is {program.expected!r}"), ""
    long = [l for l in said.splitlines() if l]
    return None, f"{path.stat().st_size} bytes" + (f", {len(long)} methods past 8,000 bytes: {'; '.join(long)}" if long else "")


def corpus(java: Path, only: str | None, jars: Path) -> subprocess.CompletedProcess:
    """`run.py`'s accept cases on `geng-jvm`, each JAR left in `jars`."""
    cmd = [sys.executable, str(HERE / "run.py"), "-t", "geng-jvm", "-k", "accept", "-j", str(min(20, os.cpu_count() or 4))]
    return native.sh([*cmd, *(["-f", only] if only else [])], REPO, {**os.environ, "JAVA21": str(java), "GENG_JVM_JARS": str(jars), "GENG_JVM_BUILT": "1"}, 3600)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("-f", "--filter")
    parser.add_argument("--java")
    parser.add_argument("--d8", type=Path, default=R8 if R8.exists() else None)
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    java = java_home(args.java)
    programs = native.collect(args.filter)
    jars = WORK / "jars"
    shutil.rmtree(jars, ignore_errors=True)
    jars.mkdir()
    runtime, driver = build_runtime(java), build_driver()
    with ThreadPoolExecutor(8) as pool:
        ran = pool.submit(corpus, java, args.filter, jars)
        tests = {name: pool.submit(held, java, runtime, name) for name in ("Model", "Prims", "Tasks")}
        results = list(pool.map(lambda p: check(driver, runtime, java, p), programs))
        tests = {f"{name}.java": test.result() for name, test in tests.items()} | {"signatures": signatures(), "core rows": core_rows()}
        ran = ran.result()
    none = "no cases matched" in ran.stderr
    if ran.returncode != 0 and not none:
        tests["corpus"] = ran.stdout + ran.stderr
    elif not none:
        print(ran.stdout)
    if args.d8:
        paths = sorted(jars.glob("*.jar")) + [WORK / p.name / "app.jar" for p, (why, _) in zip(programs, results) if why is None]
        tests["D8"] = "\n".join(f"{path}: {said}" for path, said in dex(java, args.d8, paths).items()) or None
        print(f"{len(paths)} JARs handed to D8")
    for name, why in tests.items():
        print(f"FAIL  {name}\n" + native.indent(why) if why else f"ok    {name}")
    failed = 0
    for program, (why, note) in zip(programs, results):
        failed += why is not None
        print(f"{'FAIL ' if why else 'ok   '} {program.name}  {note}" + (f"\n{native.indent(why)}" if why else ""))
    print(f"{len(programs) - failed}/{len(programs)} of the native gate's programs")
    return 1 if failed or any(tests.values()) or (not programs and none) else 0


if __name__ == "__main__":
    sys.exit(main())
