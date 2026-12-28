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


def main() -> int:
    node, driver, runtime, stage, root, app = sys.argv[1:]
    classes = Path(app + ".classes")
    shutil.rmtree(classes, ignore_errors=True)
    wrote = subprocess.run(driving(node, driver, stage, str(classes), f"--root={root}"))
    if wrote.returncode != 0:
        return wrote.returncode
    jar(Path(app), [classes, Path(runtime)])
    # `jvm.py` hands every JAR of a run to D8 at its end.
    kept = os.environ.get("GENG_JVM_JARS")
    if kept:
        shutil.copyfile(app, Path(kept) / f"{os.getpid()}-{Path(app).stat().st_mtime_ns}.jar")
    return 0


if __name__ == "__main__":
    sys.exit(main())
