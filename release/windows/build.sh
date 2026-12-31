#!/usr/bin/env bash
# Cross-compiles Geng for Windows on Linux (docs/m4-windows.md §WN30, §WN31):
#
#   release/windows/build.sh OUT.exe
#
# with this tree's compiler/app, which has to be built, and the cross toolchain
# scripts/windows-toolchain.sh prepares. It needs about 10 GB of memory, and
# about 8 with GENG_C_PARTS=2.
set -e
[ $# = 1 ] || { echo "usage: release/windows/build.sh OUT.exe" >&2; exit 2; }
out=$(realpath -m "$1")
root=$(cd "$(dirname "$0")/../.." && pwd)
[ -x "$root/compiler/app" ] || { echo "windows/build.sh: compiler/app is not built: (cd compiler && devbox run build)" >&2; exit 1; }
eval "$("$root/scripts/windows-toolchain.sh")"
mkdir -p "$(dirname "$out")"
export GENG_STD=$root/std GENG_C_PARTS=${GENG_C_PARTS:-8} NIX_HARDENING_ENABLE=
export GENG_CC=x86_64-w64-mingw32-clang GENG_LDFLAGS=$GENG_WINDOWS_LDFLAGS
cd "$root/compiler/native"
../app make Main --platform=windows --output="$out"
