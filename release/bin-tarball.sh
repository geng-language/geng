#!/bin/sh
# Builds the binary tarball from a source tarball, in the AlmaLinux 8 image
# with no network (docs/releasing.md §RL22.3): glibc 2.28 is the oldest of the
# distributions the release is tried on, and what is built there runs on all
# of them. The build's own check runs on the install before it is packed.
#
#   release/bin-tarball.sh path/to/geng-VERSION-src.tar.gz OUTDIR
#
# OUTDIR receives geng-VERSION-linux-x64.tar.xz, which unpacks to
# geng-VERSION/bin/geng and geng-VERSION/lib/geng/.
set -eu
tarball=$(cd "$(dirname "${1:?the source tarball}")" && pwd)/$(basename "$1")
out=${2:?the directory to write the binary tarball to}
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$out"
out=$(cd "$out" && pwd)
image=geng-src-rhel8
podman image exists "$image" ||
    podman build -q -t "$image" -f "$here/containers/rhel8/Containerfile" "$here/containers"
exec podman run --rm --network=none --memory=24g --userns=keep-id \
    -v "$out:/out:Z" -v "$tarball:/tmp/src.tar.gz:ro,Z" "$image" sh -c '
set -eu
t0=$(date +%s)
tar -xzf /tmp/src.tar.gz
cd geng-*-src
echo "== $(. /etc/os-release && echo "$PRETTY_NAME"), glibc $(ldd --version | head -n 1 | sed "s/.* //")"
./build.sh
./build.sh dist /out
echo "== $(($(date +%s) - t0)) s"
'
