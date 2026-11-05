#!/usr/bin/env bash
# The Windows cross toolchain (docs/m4-windows.md D1073, §WN13): nixpkgs'
# ucrt64 clang and gcc, mcfgthreads and Wine, at devbox.json's nixpkgs pin,
# built as out-links into a directory of their own (by default
# .harness-work/windows-toolchain), and printed as the shell lines that put
# them on PATH:
#
#   eval "$(scripts/windows-toolchain.sh)"
#
# They are not devbox packages: as packages, their include and lib
# directories join NIX_CFLAGS_COMPILE and NIX_LDFLAGS, so that every Linux
# compile in the shell saw Windows headers, and a native corpus case changed
# what it printed (§WN13).
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dir=${1:-$root/.harness-work/windows-toolchain}
rev=$(grep -o 'github:NixOS/nixpkgs/[0-9a-f]*#clang"' "$root/devbox.json" | sed 's/.*nixpkgs\/\([0-9a-f]*\)#.*/\1/')
[ -n "$rev" ] || { echo "windows-toolchain: no nixpkgs pin for clang in devbox.json" >&2; exit 1; }
mkdir -p "$dir"
np=github:NixOS/nixpkgs/$rev
link() { [ -e "$dir/$1" ] || nix build --out-link "$dir/$1" "$np#$2" >&2; }
link clang pkgsCross.ucrt64.buildPackages.clang
link gcc pkgsCross.ucrt64.stdenv.cc
link mcf pkgsCross.ucrt64.windows.mcfgthreads
link wine wineWow64Packages.stable
echo "export PATH=\"$dir/clang/bin:$dir/gcc/bin:$dir/wine/bin:\$PATH\""
# gcc's thread model is mcf, and every link asks for -lmcfgthread (§WN2).
echo "export GENG_WINDOWS_LDFLAGS=\"-L$dir/mcf/lib -static\""
