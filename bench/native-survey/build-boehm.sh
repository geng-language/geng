#!/usr/bin/env bash
# Builds Boehm GC 8.2.12 from source against the *system* glibc into
# .harness-work/boehm (ignored). The nix store's boehm-gc-8.2.12 is linked
# against nix's glibc 2.42 and will not load into a program linked against the
# system glibc 2.39 (GLIBC_ABI_GNU2_TLS not found), so the survey builds its own.
# Same version as the nix one; configure flags are Boehm's defaults (threads on).
set -euo pipefail
REPO=$(cd "$(dirname "$0")/../.." && pwd)
PREFIX=$REPO/.harness-work/boehm
SRC=$REPO/.harness-work/boehm-src
VER=8.2.12
if [ -f "$PREFIX/lib/libgc.a" ]; then echo "already built: $PREFIX"; exit 0; fi
mkdir -p "$SRC"
cd "$SRC"
[ -f gc-$VER.tar.gz ] || curl -fsSL -o gc-$VER.tar.gz \
  https://github.com/ivmai/bdwgc/releases/download/v$VER/gc-$VER.tar.gz
tar xzf gc-$VER.tar.gz
cd gc-$VER
CC=gcc ./configure --prefix="$PREFIX" --enable-static --disable-shared \
  --enable-threads=posix --disable-docs >/dev/null
systemd-run --user --scope -p MemoryMax=8G -q make -j16 >/dev/null
make install >/dev/null
echo "built: $PREFIX"
