#!/usr/bin/env python3
"""The JVM backend's check (`docs/m6-jvm.md` §JV11 to §JV30).

    ./harness/jvm.py [-f pattern] [-j JOBS]
    ./harness/jvm.py --embed

At once:

- the accept corpus, built by `geng make` on `run.py`'s target `geng-jvm`;
- `harness/native/`'s programs, each pure with one authored answer;
- `harness/jvm-runtime/`'s, which hold the runtime where no program here
  reaches it: shared storage (Model), the primitives at every shape (Prims),
  the scheduler (Tasks);
- `harness/jvm-library/`, a library with every kind of value, called by a Java
  program beside it, and the corpus's pure cases each as a library, all loaded
  into one Java program (§JV28);
- the primitives' types against native's, in `geng_prim.h`.

Every JAR then goes to Android's D8 at API 26, which must take it with no
warning. `--embed` writes the runtime's classes into the compiler instead.

The JDK is devbox's, or JAVA21's.
"""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
WORK = REPO / ".harness-work" / "jvm"
PACKAGE = REPO / "internal" / "jvm-backend"
R8 = REPO / ".harness-work" / "r8-9.6.3.jar"
R8_URL = "https://dl.google.com/android/maven2/com/android/tools/r8/9.6.3/r8-9.6.3.jar"
R8_SHA256 = "1b6a1ae2e088c7821256c71e1e5df7b0d0b1e4ed397bede779bfe116754895ac"

sys.path.insert(0, str(HERE))
import native  # noqa: E402
import run  # noqa: E402

sys.path.insert(0, str(HERE / "jvm-backend"))
from link import driving, jar  # noqa: E402

# A program that is about native's own memory still has an answer to give here.
CAP = ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=4G", "-p", "MemorySwapMax=0"]


def r8_jar() -> Path:
    """Android's D8 and R8, fetched once and held to its hash (`bench/jvm/survey/run.sh` has the same release)."""
    if not R8.exists() or hashlib.sha256(R8.read_bytes()).hexdigest() != R8_SHA256:
        R8.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(R8_URL, timeout=120) as got:
            data = got.read()
        if hashlib.sha256(data).hexdigest() != R8_SHA256:
            raise SystemExit(f"{R8_URL} is not the file it was: its SHA-256 is {hashlib.sha256(data).hexdigest()}")
        R8.write_bytes(data)
    return R8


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
    sources = {f.name: f for f in sorted(PACKAGE.glob("runtime/geng/**/*.java"))}
    if instead:
        sources[instead.name] = instead
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    made = native.sh([str(java / "bin/javac"), "--release", "21", "-Xlint:all", "-Werror", "-d", str(out), *map(str, sources.values())], out, dict(os.environ))
    if made.returncode != 0:
        raise SystemExit("the runtime does not compile:\n" + made.stdout + made.stderr)
    return out


EMBEDDED = PACKAGE / "src/Geng/Jvm/Runtime.geng"


def bundle(classes: Path) -> bytes:
    """The class files as `Geng.Jvm.Jar.unpack` reads them."""
    return b"".join(str(f.relative_to(classes)).encode() + b"\0" + str(f.stat().st_size).encode() + b"\0" + f.read_bytes() for f in sorted(classes.rglob("*.class")))


def embedded(classes: Path) -> str:
    """`Geng.Jvm.Runtime`: the classes `javac` made of the runtime, and a hash of what they were made of."""
    import beam

    data = bundle(classes)
    return "\n".join([
        "module Geng.Jvm.Runtime exposing (classes, sources)",
        "",
        "{-| The runtime every JVM program is put in a JAR with, compiled",
        "(`docs/m6-jvm.md` §JV21, Dnene255), so that a program with no Java of its own is",
        "built with no JDK.",
        "",
        "**This module is generated.** `./harness/jvm.py --embed` writes it from",
        "`internal/jvm-backend/runtime/`, and a plain run holds it to those files.",
        "",
        "@docs classes, sources",
        "",
        "-}",
        "",
        "",
        "{-| The class files, as [`Geng.Jvm.Jar.unpack`](Geng-Jvm-Jar#unpack) reads",
        "them. -}",
        "classes : String",
        "classes =",
        "    " + beam.literal(base64.b64encode(gzip.compress(data, 9, mtime=0)).decode()),
        "",
        "",
        "{-| The SHA-256 of the Java the classes were compiled from. -}",
        "sources : String",
        "sources =",
        f'    "{source_hash()}"',
        "",
    ])


def source_hash() -> str:
    found = hashlib.sha256()
    for f in sorted(PACKAGE.glob("runtime/geng/**/*.java")):
        found.update(f.name.encode() + b"\0" + f.read_bytes() + b"\0")
    return found.hexdigest()


def carried(classes: Path) -> str | None:
    """What the compiler carries is the runtime as it is: its source, and the classes devbox's `javac` makes of it, which another need not write alike."""
    have = EMBEDDED.read_text() if EMBEDDED.exists() else ""
    packed = max(re.findall(r'"([A-Za-z0-9+/=]*)"', have), key=len, default="")
    same = f'"{source_hash()}"' in have and (os.environ.get("JAVA21") or gzip.decompress(base64.b64decode(packed)) == bundle(classes))
    return None if same else f"the carried runtime has drifted from {PACKAGE.relative_to(REPO)}/runtime: run ./harness/jvm.py --embed"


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


MANIFEST = '[application]\ngeng = "0.1.0 <= v"\nruntime = "jdk"\ntarget = "jvm"\nsource-directories = ["src"]\n\n[dependencies]\n'
SUMS = """module Main exposing (main)

import Console
import Task exposing (Task)


@externPure(java, "org.example.Sums", "sum")
sum : Array Int -> Int -> Int


main : Task Never {}
main =
    Console.write (String.fromInt (sum [ 1, 2 ] 3) ++ "\\n")
"""


def commands(java: Path) -> str | None:
    """`geng make` and `geng run` by hand (§JV21): what needs a JDK and what does not, and each refusal, by words of it."""
    home = WORK / "commands"
    shutil.rmtree(home, ignore_errors=True)
    base = {**run.TARGETS["geng-jvm"].env(), "GENG_HOME": str(home / "geng-home")}
    bare = {k: v for k, v in base.items() if k not in ("JAVA_HOME", "GENG_JAVA", "GENG_JAVAC")} | {"PATH": "/usr/bin:/bin"}
    full = {**bare, "JAVA_HOME": str(java)}
    ext = "src/Ext/org/example/Sums.java"
    java_of = "package org.example;\npublic final class Sums {{\n  public static {0} {{ int n = b; for (int x : a) n += x; return n; }}\n}}\n".format
    good = {"src/Main.geng": SUMS, ext: java_of("int sum(int[] a, int b)")}
    hello = {"src/Main.geng": "module Main exposing (main)\n\nimport Console\n\n\nmain =\n    Console.write \"hello\\n\"\n"}
    one_value = {"src/Lib.geng": "module Lib exposing (a)\n\n\na : Int\na =\n    1\n"}
    as_library = '[application]\ngeng = "0.1.0 <= v"\nruntime = "host"\ntarget = "jvm"\n{}'.format
    named = as_library('java-package = "org.example"\n')
    asked = [
        ("no JDK for a program with no Java", hello, bare, ["make", "Main"], 0, "Success"),
        ("run", good, full, ["run", "Main"], 0, "6\n"),
        ("no javac", good, {**bare, "GENG_JAVAC": "/nowhere/javac"}, ["make", "Main"], 1, "I CANNOT RUN JAVAC"),
        ("javac refuses", {**good, ext: java_of("int sum(int[] a, int c)")}, full, ["make", "Main"], 1, "JAVAC REFUSED A PACKAGE'S JAVA"),
        ("a wider type", {**good, ext: java_of("int sum(int[] a, long b)").replace("n = b", "n = (int) b")}, full, ["make", "Main"], 1, "public static int org.example.Sums.sum(int[], long)"),
        ("another name", {**good, ext: java_of("int total(int[] a, int b)")}, full, ["make", "Main"], 1, "the class has no public static method sum"),
        ("not public", {**good, ext: java_of("int sum(int[] a, int b)").replace("  public static", "  static")}, full, ["make", "Main"], 1, "the class has no public static method sum"),
        ("no file", {"src/Main.geng": SUMS}, full, ["make", "Main"], 1, "no package of this build has src/Ext/org/example/Sums.java"),
        ("no main", {"src/Main.geng": "module Main exposing (x)\n\n\nx : Int\nx =\n    1\n"}, full, ["make", "Main"], 1, "NO MAIN"),
        ("JavaScript asked for", hello, full, ["make", "Main", "--output=app.js"], 1, "THAT OUTPUT IS NOT A JVM PROGRAM"),
        ("tests", hello, full, ["test"], 1, "NO TEST RUNNER"),
        ("a library with no package", {"geng.toml": as_library(""), **one_value}, bare, ["make", "Lib"], 1, "has to say java-package"),
        ("a package with a capital", {"geng.toml": as_library('java-package = "org.Example"\n'), **one_value}, bare, ["make", "Lib"], 1, "is not a package's name"),
        ("a package of Java's own", {"geng.toml": as_library('java-package = "java.lib"\n'), **one_value}, bare, ["make", "Lib"], 1, "is not a package's name"),
        ("a package for a program", {"geng.toml": MANIFEST.replace('"jdk"', '"jdk"\njava-package = "org.example"'), **hello}, bare, ["make", "Main"], 1, "are for a library that Java calls"),
        ("a library, with no JDK", {"geng.toml": named, **one_value}, bare, ["make", "Lib", "--output=lib.jar"], 0, "Success"),
        ("a library run", {"geng.toml": named, **one_value}, full, ["run", "Lib"], 1, "NOT AN APPLICATION"),
        ("a type of the module's name", {"geng.toml": named, "src/Lib.geng": "module Lib exposing (Lib(..), a)\n\n\ntype Lib\n    = Lib Int\n\n\na : Lib\na =\n    Lib 1\n"}, bare, ["make", "Lib"], 1, "two classes would be Lib"),
        ("two exports of one name", {"geng.toml": named, "src/Lib.geng": "module Lib exposing (new, new_)\n\n\nnew : Int\nnew =\n    1\n\n\nnew_ : Int\nnew_ =\n    1\n"}, bare, ["make", "Lib"], 1, "two methods of Lib would be new_ ()I"),
        ("an array of nothing", {"geng.toml": named, "src/Lib.geng": "module Lib exposing (a)\n\n\na : Array {} -> Int\na all =\n    Array.length all\n"}, bare, ["make", "Lib"], 1, "Lib.a has an array of {}"),
        ("a library's Java", {"geng.toml": named, **one_value, "src/Ext/Shell.java": "class Shell { long a = org.example.Lib.a() + ghidra.Of.b; }"}, full, ["make", "Lib"], 1, "JAVAC REFUSED THIS LIBRARY'S JAVA"),
        ("a library's row", {"geng.toml": named, "src/Lib.geng": SUMS.split("main :")[0].replace("Main exposing (main)", "Lib exposing (sum)").replace("import Console\nimport Task exposing (Task)\n", ""), ext: java_of("int sum(int[] a, long b)").replace("n = b", "n = (int) b")}, full, ["make", "Lib"], 1, "public static int org.example.Sums.sum(int[], long)"),
        ("java-libraries", {"geng.toml": named + 'java-libraries = ["src/Ext"]\n', **one_value, "src/Ext/Shell.java": "class Shell { long a = org.example.Lib.a(); }"}, full, ["make", "Lib"], 0, "Success"),
        ("java-libraries that is not there", {"geng.toml": named + 'java-libraries = ["jars"]\n', **one_value, "src/Ext/Shell.java": "class Shell {}"}, full, ["make", "Lib"], 1, "NO SUCH JAVA LIBRARY"),
    ]

    def one(k: int) -> str | None:
        name, files, env, args, status, words = asked[k]
        at = home / str(k)
        for file, text in {"geng.toml": MANIFEST, **files}.items():
            (at / file).parent.mkdir(parents=True, exist_ok=True)
            (at / file).write_text(text)
        ran = native.sh([str(REPO / "compiler/app"), *args], at, {**env, "GENG_HOME": str(at / "geng-home")})
        said = ran.stdout + ran.stderr
        left = [p.name for p in at.glob("*.jvm-build")]
        if ran.returncode != status or " ".join(words.split()) not in " ".join(said.split()) or left:
            return f"{name}: exit {ran.returncode}, and {status} was wanted with {words!r}" + (f"; {left} left behind" if left else "") + "\n" + native.indent(said)
        return None

    with ThreadPoolExecutor(6) as pool:
        return "\n".join(why for why in pool.map(one, range(len(asked))) if why) or None


def make_library(java: Path, at: Path) -> tuple[Path, str | None]:
    """The library in `at`, by `geng make`, and why there is none."""
    env = {**run.TARGETS["geng-jvm"].env(), "JAVA_HOME": str(java), "GENG_HOME": str(at / "geng-home")}
    made = native.sh([str(REPO / "compiler/app"), "make", "Library", "--output=library.jar"], at, env)
    return at / "library.jar", None if made.returncode == 0 else "it does not build:\n" + native.indent(made.stdout + made.stderr)


def library(java: Path) -> str | None:
    """`harness/jvm-library/`, called from Java, whose compiler holds the classes to what `Host.java` says they are."""
    at = WORK / "library"
    shutil.rmtree(at, ignore_errors=True)
    shutil.copytree(HERE / "jvm-library", at, ignore=shutil.ignore_patterns("geng_packages", ".geng"))
    plugin = at / "plugin/org/example/host/Plugin.java"
    plugin.parent.mkdir(parents=True)
    plugin.write_text("package org.example.host;\npublic interface Plugin { int run(int n); }\n")
    (at / "host-lib").mkdir()
    made = native.sh([str(java / "bin/javac"), "--release", "21", "-d", str(at / "plugin-classes"), str(plugin)], at, dict(os.environ))
    if made.returncode != 0:
        return made.stdout + made.stderr
    jar(at / "host-lib/host.jar", [at / "plugin-classes"])
    jar_, why = make_library(java, at)
    if why:
        return why
    jars = f"{jar_}{os.pathsep}{at / 'host-lib/host.jar'}"
    made = native.sh([str(java / "bin/javac"), "--release", "21", "-Xlint:all", "-Werror", "-cp", jars, "-d", str(at / "host"), "Host.java"], at, dict(os.environ))
    if made.returncode != 0:
        return "its host does not compile:\n" + native.indent(made.stdout + made.stderr)
    ran = native.sh([*CAP, str(java / "bin/java"), "-Xverify:all", "-cp", f"{at / 'host'}{os.pathsep}{jars}", "Host", str(jar_)], at, dict(os.environ), 120)
    return None if ran.returncode == 0 and ran.stdout.strip() == "ok" else ran.stdout + "\n".join(ran.stderr.splitlines()[:12])


def libraries(java: Path, jobs: int, only: list[str] | None) -> tuple[str | None, int]:
    """The corpus's pure cases, each a library with a package of its own, in one Java program; and how many."""
    import embed

    target = run.TARGETS["geng-jvm"]
    # A library is no program, so it has no os (D621).
    features = target.features - {"os"}
    cases = [c for c in run.load_cases(["accept"]) if c.shape == "pure" and all(f in features for f in c.requires) and not target.skipped(c) and (not only or any(f in c.name for f in only))]
    if not cases:
        return None, 0
    home = WORK / "library-cases"
    shutil.rmtree(home, ignore_errors=True)

    def one(k: int) -> tuple[list[str], str | None]:
        at = home / cases[k].name
        shutil.copytree(cases[k].path / "src", at / "src")
        (at / "src/Library.geng").write_text(embed.LIBRARY)
        # A library's own Java is compiled against the library, where the runtime has moved.
        for source in (at / "src").rglob("*.java"):
            source.write_text(re.sub(r"^import geng\.", f"import case_{k}.lib.geng.", source.read_text(), flags=re.M))
        manifest, text = target.manifest(application={"runtime": "host", "java-package": f"case_{k}.lib"})
        (at / manifest).write_text(text)
        jar_, why = make_library(java, at)
        return [f"case_{k}.lib", str(jar_), str(at / "out.txt")], why and f"{cases[k].name}: {why}"

    with ThreadPoolExecutor(jobs) as pool:
        made = list(pool.map(one, range(len(cases))))
    # Some have rows for every target but this one, which run.py passes over too.
    apart = [k for k, (_, why) in enumerate(made) if why and "NOT AVAILABLE ON THIS TARGET" in why]
    cases, made = [c for k, c in enumerate(cases) if k not in apart], [m for k, m in enumerate(made) if k not in apart]
    wrong = [why for _, why in made if why]
    ran = java_test(java, "Libraries", [], [a for args, why in made if not why for a in args])
    if ran.returncode != 0:
        wrong.append(ran.stdout + "\n".join(ran.stderr.splitlines()[:12]))
    for case, (args, why) in zip(cases, made):
        out = Path(args[2])
        got = run.normalize(out.read_text()) if out.exists() else "nothing"
        if not why and got != run.normalize(case.expected()):
            wrong.append(f"{case.name}: it answered\n" + native.indent(got[:600]))
    return "\n".join(wrong) or None, len(cases)


# So short that nearly every function is cut into pieces (§JV30), which few real
# programs are long enough for. One simple call is some 30 bytes.
CUT = 150


def build(driver: Path, runtime: Path, program: native.Program, limit: int | None = None) -> tuple[Path | None, str]:
    """The program's JAR and what the driver said, or none and why. `limit` is how long a method may be, where not as long as HotSpot compiles."""
    target = run.TARGETS["geng-jvm"]
    out = WORK / (program.name if limit is None else f"{program.name}-cut")
    shutil.rmtree(out, ignore_errors=True)
    native.stage(target, program, out / "stage")
    env = {**target.env(), "GENG_STAGE_WRITE": f"passed:{run.STAGE_DIR}/passed"}
    made = native.sh(target.compile_cmd("Main", "app"), out / "stage", env)
    if made.returncode != 0:
        return None, "the front end failed:\n" + native.indent(made.stdout + made.stderr)
    wrote = native.sh(driving(run.devbox_bin() / "node", driver, str(out / "stage" / run.STAGE_DIR / "passed"), str(out / "classes"), f"--root={program.module}.answer", *([] if limit is None else [f"--limit={limit}"])), out, env)
    if wrote.returncode != 0:
        return None, "the JVM backend failed:\n" + native.indent(wrote.stdout + wrote.stderr)
    jar(out / "app.jar", [out / "classes", runtime])
    return out / "app.jar", wrote.stdout


def check(driver: Path, runtime: Path, java: Path, program: native.Program) -> tuple[str | None, str]:
    """A program as it is, and again with everything cut."""
    why, note = checked(driver, runtime, java, program, None)
    cut = None if why else checked(driver, runtime, java, program, CUT)[0]
    return why or (cut and f"with methods cut at {CUT} bytes, {cut}"), note


def checked(driver: Path, runtime: Path, java: Path, program: native.Program, limit: int | None) -> tuple[str | None, str]:
    path, said = build(driver, runtime, program, limit)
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


def corpus(jobs: int, only: list[str] | None, jars: Path, limit: int | None = None) -> subprocess.CompletedProcess:
    """`run.py`'s accept cases on `geng-jvm`, each JAR left in `jars`."""
    cut = {} if limit is None else {"GENG_JVM_METHOD_LIMIT": str(limit)}
    cmd = [sys.executable, str(HERE / "run.py"), "-t", "geng-jvm", "-k", "accept", "-j", str(jobs)]
    return native.sh([*cmd, *(a for f in only or [] for a in ("-f", f))], REPO, {**os.environ, "GENG_JVM_JARS": str(jars), **cut}, 3600)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("-f", "--filter", action="append", help="only cases and programs whose name contains this; given more than once, any of them")
    parser.add_argument("-j", "--jobs", type=int, default=min(20, os.cpu_count() or 4))
    parser.add_argument("--embed", action="store_true", help="write the runtime's classes into Geng.Jvm.Runtime, and stop")
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    java = run.java_home()
    if not (java / "bin/javac").exists():
        raise SystemExit("no JDK: `devbox install`, or name one's home with JAVA21")
    if args.embed:
        EMBEDDED.write_text(embedded(build_runtime(java)))
        print(f"{EMBEDDED.relative_to(REPO)} written: {EMBEDDED.stat().st_size:,} bytes")
        return 0
    r8 = r8_jar()
    programs = [p for p in native.collect(None) if not args.filter or any(f in p.name for f in args.filter)]
    jars = WORK / "jars"
    shutil.rmtree(jars, ignore_errors=True)
    jars.mkdir()
    jars_cut = WORK / "jars-cut"
    shutil.rmtree(jars_cut, ignore_errors=True)
    jars_cut.mkdir()
    runtime, driver = build_runtime(java), build_driver()
    with ThreadPoolExecutor(max(4, args.jobs)) as pool:
        ran = pool.submit(corpus, max(1, args.jobs // 2), args.filter, jars)
        ran_cut = pool.submit(corpus, max(1, args.jobs // 2), args.filter, jars_cut, CUT)
        tests = {name: pool.submit(held, java, runtime, name) for name in ("Model", "Prims", "Tasks")}
        by_hand, hosted = pool.submit(commands, java), pool.submit(library, java)
        many = pool.submit(libraries, java, max(1, args.jobs // 2), args.filter)
        results = list(pool.map(lambda p: check(driver, runtime, java, p), programs))
        tests = {f"{name}.java": test.result() for name, test in tests.items()} | {"signatures": signatures(), "core rows": core_rows(), "carried runtime": carried(runtime), "commands": by_hand.result(), "a library": hosted.result(), "libraries of the corpus": many.result()[0]}
        ran, ran_cut = ran.result(), ran_cut.result()
    none = "no cases matched" in ran.stderr
    for name, it in (("corpus", ran), (f"corpus, methods cut at {CUT} bytes", ran_cut)):
        if it.returncode != 0 and not none:
            tests[name] = it.stdout + it.stderr
        elif not none:
            print(it.stdout.strip().splitlines()[-1] + f"  ({name})")
    paths = sorted(jars.glob("*.jar")) + sorted(jars_cut.glob("*.jar")) + [WORK / p.name / "app.jar" for p, (why, _) in zip(programs, results) if why is None] + [p for p in [WORK / "library/library.jar"] if p.exists()]
    tests["D8"] = "\n".join(f"{path}: {said}" for path, said in dex(java, r8, paths).items()) or None
    print(f"{many.result()[1]} of the corpus's pure cases as libraries in one Java program")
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
