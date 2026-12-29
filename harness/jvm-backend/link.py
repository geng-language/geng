"""How `jvm.py` runs the driver, and makes a JAR of what it writes (docs/m6-jvm.md JV8). `geng make` makes a program's own."""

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
