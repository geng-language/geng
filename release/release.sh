#!/bin/sh
# A release, made and checked on this machine: what a tag's release workflow
# will run, and what can be run by hand until there is one.
#
#   release/release.sh OUTDIR [--allow-dirty]
#
# 1. release/src-tarball.py: OUTDIR/geng-VERSION-src.tar.gz, from what git
#    holds at HEAD, with the front end's seed checked against the sources
#    (it refuses a tree with changes not committed, unless --allow-dirty);
# 2. release/bin-tarball.sh: OUTDIR/geng-VERSION-linux-x64.tar.xz, built from
#    the source tarball in the AlmaLinux 8 image with no network;
# 3. release/gate.sh: the binary tarball used as a user would, in the AlmaLinux
#    8 and 9 and Ubuntu 24.04 images;
# 4. release/apps.sh: puritty, the Story Point Saloon and Oh No! Type! built
#    and tested with it;
# 5. OUTDIR/SHA256SUMS, and release/notes/VERSION.md as OUTDIR/NOTES.md.
#
# Steps 3 and 4 both run even if one fails; the logs are in OUTDIR/logs/. The
# exit status is 1 if any step failed. It needs podman and the devbox, and runs
# outside the devbox. VERSION is compiler/package.json's.
set -eu
out=${1:?the directory to write the release to}
shift
dirty=
[ "${1:-}" = --allow-dirty ] && dirty=--allow-dirty
here=$(cd "$(dirname "$0")" && pwd)
tree=$(dirname "$here")
mkdir -p "$out/logs"
out=$(cd "$out" && pwd)
version=$(sed -n 's/^ *"version": *"\([^"]*\)".*/\1/p' "$tree/compiler/package.json" | head -n 1)
src=$out/geng-$version-src.tar.gz
bin=$out/geng-$version-linux-x64.tar.xz
status=0
# a tarball left from an earlier run must not pass for this one's
rm -f "$src" "$bin" "$out/SHA256SUMS" "$out/NOTES.md"
say() { echo; echo "### $*"; }

say "1. the source tarball"
(cd "$tree" && devbox run -- python3 release/src-tarball.py --out "$out" $dirty) 2>&1 | tee "$out/logs/src-tarball.log"
[ -f "$src" ] || { echo "release.sh: no $src" >&2; exit 1; }

say "2. the binary tarball, from it"
"$here/bin-tarball.sh" "$src" "$out" 2>&1 | tee "$out/logs/bin-tarball.log"
[ -f "$bin" ] || { echo "release.sh: no $bin" >&2; exit 1; }

say "3. the release gate"
GENG_GATE_OUT=$out/logs "$here/gate.sh" "$bin" || status=1

say "4. the applications"
GENG_APPS_OUT=$out/logs "$here/apps.sh" "$bin" || status=1

say "5. the sums and the notes"
(cd "$out" && sha256sum "$(basename "$src")" "$(basename "$bin")" >SHA256SUMS && cat SHA256SUMS)
if [ -f "$here/notes/$version.md" ]; then
    cp "$here/notes/$version.md" "$out/NOTES.md"
else
    echo "no release/notes/$version.md"
    status=1
fi

echo
if [ "$status" = 0 ]; then echo "release $version: every step passed, in $out"; else echo "release $version: a step failed; the logs are in $out/logs"; fi
exit "$status"
