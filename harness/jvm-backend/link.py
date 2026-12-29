#!/usr/bin/env python3
"""link.py NODE DRIVER RUNTIME STAGE ROOT APP: a stage's Core as the JAR of a program whose root is ROOT."""

import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path


def jar(path: Path, roots: list[Path]) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\nMain-Class: geng.Main\n\n")
        for root in roots:
            for file in sorted(root.rglob("*.class")):
                z.write(file, str(file.relative_to(root)))


def driving(node: Path | str, driver: Path | str, *args: str) -> list[str]:
    """The driver under node, with the stack it is told it has: at the usual 8 MB a deep program's is a fault that says nothing."""
    return ["sh", "-c", 'ulimit -s 1048576; exec "$@"', "sh", str(node), "--stack-size=1000000", str(driver), *args]


def java_files(project: Path) -> list[Path]:
    """The Java of a project's own, its packages' and the standard packages' (docs/m6-jvm.md JV20)."""
    std = Path(__file__).resolve().parents[2] / "std"
    homes = [project, *sorted(project.glob("packages/*")), std / "log", std / "test"]
    return [f for home in homes for f in sorted((home / "src" / "Ext").rglob("*.java"))]


def main() -> int:
    node, driver, runtime, stage, root, app = sys.argv[1:]
    classes = Path(app + ".classes")
    shutil.rmtree(classes, ignore_errors=True)
    wrote = subprocess.run(driving(node, driver, stage, str(classes), f"--root={root}"))
    if wrote.returncode != 0:
        return wrote.returncode
    java = java_files(Path.cwd())
    made = subprocess.run([str(Path(os.environ["JAVA21"]) / "bin/javac"), "--release", "21", "-Xlint:all", "-Werror", "-cp", runtime, "-d", str(classes), *map(str, java)])
    if made.returncode != 0:
        return made.returncode
    jar(Path(app), [classes, Path(runtime)])
    # `jvm.py` hands every JAR of a run to D8 at its end.
    kept = os.environ.get("GENG_JVM_JARS")
    if kept:
        shutil.copyfile(app, Path(kept) / f"{os.getpid()}-{Path(app).stat().st_mtime_ns}.jar")
    return 0


if __name__ == "__main__":
    sys.exit(main())
