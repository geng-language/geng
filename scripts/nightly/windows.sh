#!/usr/bin/env bash
# Geng for Windows, built from this checkout and tried on the Windows that this
# WSL is in (docs/m4-windows.md §WN31): geng.exe, its zip and its MSI, unsigned,
# then release/windows/try.ps1. geng-nightly runs it after the gates, on
# beelink1, since it needs 10 GB and a Windows. The last line it prints is
# `try: pass` or what failed.
#
#   scripts/nightly/windows.sh
#
# TOOLS holds llvm-mingw-*/ and otp-*/, which `geng.exe`'s programs are built
# with; WiX and node are the machine's.
set -euo pipefail
cd "$(dirname "$0")/../.."
tools=${TOOLS:-/mnt/c/geng-nightly/tools}
work=$PWD/.harness-work/windows-toolchain-try
export GENG_WINDOWS_HOST=wsl
rm -rf "$work"
mkdir -p "$work"

release/windows/build.sh "$work/geng.exe" | tr '\r' '\n' | sed '/^ *\(Compiling.*\)\?$/d'
python3 release/windows/zip.py "$work/geng.exe" "$work" --allow-dirty
zip=$(echo "$work"/geng-*-windows-x64.zip)
version=${zip##*/geng-}
version=${version%-windows-x64.zip}
python3 release/windows/msi.py "$zip" "$work/geng.msi"
python3 release/windows/msi.py "$zip" "$work/next.msi" --version "${version%.*}.$((${version##*.} + 1))"
python3 release/windows/test_sign_check.py "$work/geng.exe" "$work/geng.msi"

there=/mnt/c/geng-nightly/try
mkdir -p "$there"
cp "$work/geng.msi" "$work/next.msi" release/windows/try.ps1 "$there/"
at=$(wslpath -w "$there")
cd /mnt/c
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$at\\try.ps1" -Msi "$at\\geng.msi" -Next "$at\\next.msi" -Tools "$(wslpath -w "$tools")" </dev/null | tr -d '\r'
