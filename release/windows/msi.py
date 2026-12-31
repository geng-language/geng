#!/usr/bin/env python3
"""Build Geng's MSI from its zip (docs/m4-windows.md §WN31).

    release/windows/msi.py geng-VERSION-windows-x64.zip [OUT.msi] [--version N.N.N]

What it installs is what the zip holds, for the user who runs it alone
(geng.wxs). WiX v7 builds it on a Windows machine reached by ssh, beelink1 or
$GENG_WINDOWS_HOST, and Windows Installer's own checks are run on it there. With
GENG_WINDOWS_HOST=wsl that is the Windows this WSL is in. --version is for
try.ps1, which replaces one version by another.
Signing comes before, for the geng.exe in the zip, and after, for the MSI:
release/windows/sign.sh.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
WIX = r"C:\Program Files\WiX Toolset v7.0\bin\wix.exe"

# Windows Installer's checks an install for one user cannot pass, and why it
# need not. ICE38 and ICE64 want each file's component keyed in the registry and
# each folder listed for removal, for a profile that roams: %LOCALAPPDATA% does
# not, and what was installed is removed all the same. ICE91 says that a file in
# a user's folder is not every user's, which is what is meant.
NOT_FOR_ONE_USER = ("ICE38", "ICE64", "ICE91")


def rtf(text: str) -> str:
    """TEXT for the licence screen, a paragraph a line."""
    out = []
    for ch in text.rstrip("\n"):
        if ch == "\n":
            out.append("\\par\n")
        elif ch in "\\{}":
            out.append("\\" + ch)
        elif ord(ch) < 128:
            out.append(ch)
        else:
            units = ch.encode("utf-16-le")
            out += [f"\\u{int.from_bytes(units[i:i + 2], 'little', signed=True)}?" for i in range(0, len(units), 2)]
    return "{\\rtf1\\ansi\\deff0{\\fonttbl{\\f0\\fnil Tahoma;}}\\f0\\fs16\n" + "".join(out) + "\\par\n}\n"


def unpack(packed: Path, stage: Path) -> str:
    """The zip's files in STAGE, without its folder; and the version it is of."""
    with zipfile.ZipFile(packed) as z:
        tops = {n.split("/", 1)[0] for n in z.namelist()}
        if len(tops) != 1 or not (found := re.fullmatch(r"geng-(\d+\.\d+\.\d+)", next(iter(tops)))):
            sys.exit(f"{packed} is not a zip of zip.py's: it unpacks to {', '.join(sorted(tops)[:3])}")
        top = found.group(0)
        for info in z.infolist():
            to = stage / info.filename.removeprefix(top + "/")
            if not to.resolve().is_relative_to(stage.resolve()):
                sys.exit(f"{packed} holds {info.filename}")
            to.parent.mkdir(parents=True, exist_ok=True)
            to.write_bytes(z.read(info))
    if not (stage / "bin/geng.exe").is_file():
        sys.exit(f"{packed} has no bin/geng.exe")
    return found.group(1)


class Windows:
    """PowerShell and files there, by ssh or, in its WSL, directly."""

    def __init__(self, host: str) -> None:
        self.host = host
        self.wsl = host == "wsl"

    def run(self, command: str) -> tuple[int, str]:
        # the login shell is PowerShell 5: `&` runs a quoted path, and
        # $LASTEXITCODE is a program's failure
        shell = ["powershell.exe", "-NoProfile", "-Command"] if self.wsl else ["ssh", "-T", "-o", "BatchMode=yes", self.host]
        done = subprocess.run([*shell, f"$ErrorActionPreference = 'Stop'; {command}; if ($LASTEXITCODE) {{ exit 1 }}"],
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, cwd="/mnt/c" if self.wsl else None)  # fmt: skip
        return done.returncode, done.stdout.decode("utf-8", "replace").replace("\r", "").strip()

    def do(self, command: str, why: str) -> str:
        code, said = self.run(command)
        if code:
            sys.exit(f"{said}\nmsi.py: {why} on {self.host}")
        return said

    def copy(self, here: Path, there: str, back: bool = False) -> None:
        if self.wsl:
            seen = subprocess.run(["wslpath", "-u", there], check=True, capture_output=True, text=True).stdout.strip()
            shutil.copyfile(*((seen, here) if back else (here, seen)))
        else:
            far = f"{self.host}:{there.replace(chr(92), '/')}"
            subprocess.run(["scp", "-q", *((far, here) if back else (here, far))], check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("zip", type=Path)
    parser.add_argument("out", type=Path, nargs="?")
    parser.add_argument("--version")
    args = parser.parse_args()
    out = args.out or args.zip.with_suffix(".msi")
    windows = Windows(os.environ.get("GENG_WINDOWS_HOST", "beelink1"))

    with tempfile.TemporaryDirectory(prefix="geng-msi-") as d:
        work = Path(d)
        stage = work / "src/stage"
        version = unpack(args.zip, stage)
        version = args.version or version
        (work / "src/License.rtf").write_text(rtf((stage / "LICENSE").read_text()), encoding="ascii")
        (work / "src/geng.wxs").write_bytes((HERE / "geng.wxs").read_bytes())
        with tarfile.open(work / "src.tar", "w") as tar:
            tar.add(work / "src", arcname=".")
        there = windows.do(f'(New-Item -ItemType Directory "$env:TEMP\\geng-msi-{os.getpid()}").FullName', "no folder could be made")
        try:
            windows.copy(work / "src.tar", there + "\\src.tar")
            said = windows.do(f"Set-Location '{there}'; tar -xf src.tar; if ($LASTEXITCODE) {{ exit 1 }}; "
                              f"& '{WIX}' build -nologo -arch x64 -ext WixToolset.UI.wixext -ext WixToolset.Util.wixext "
                              f"-d Version={version} -bindpath stage=stage -o geng.msi geng.wxs", "wix cannot build it")
            skipped = " ".join(f"-sice {ice}" for ice in NOT_FOR_ONE_USER)
            said += "\n" + windows.do(f"Set-Location '{there}'; & '{WIX}' msi validate -nologo {skipped} geng.msi", "Windows Installer's checks refuse it")
            # ICE61 says that a newer version is replaced too, which is meant
            print("\n".join(line for line in said.splitlines() if line and "ICE61" not in line), end="")
            windows.copy(work / "geng.msi", there + "\\geng.msi", back=True)
        finally:
            windows.run(f"Remove-Item -Recurse -Force '{there}'")
        out.write_bytes((work / "geng.msi").read_bytes())
    print(f"{out}: {out.stat().st_size:,} bytes, Geng {version}")


if __name__ == "__main__":
    main()
