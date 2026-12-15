#!/bin/sh
# Builds a source tarball as a user would, in one of release/containers'
# images and with no network: unpack, ./build.sh, install, check
# (docs/releasing.md §RL12). The image is built first if it is not there.
#
#   release/try.sh noble|rhel8|rhel9 path/to/geng-VERSION-src.tar.gz [OUT]
#
# OUT, when given, receives the front end the build made (app) and the seed it
# replaced (app.prev), to compare when they differ, and the installed prefix
# as geng-install.tar.gz, once its check passes.
set -eu
distro=${1:?noble, rhel8 or rhel9}
tarball=$(cd "$(dirname "${2:?the tarball}")" && pwd)/$(basename "$2")
out=${3:-}
here=$(cd "$(dirname "$0")" && pwd)
mount=
if [ -n "$out" ]; then
    mkdir -p "$out"
    mount="-v $(cd "$out" && pwd):/out:Z"
fi
image=geng-src-$distro
podman image exists "$image" ||
    podman build -q -t "$image" -f "$here/containers/$distro/Containerfile" "$here/containers"
# shellcheck disable=SC2086 # $mount is empty or two words
exec podman run --rm --network=none --memory=24g --userns=keep-id $mount \
    -v "$tarball:/tmp/src.tar.gz:ro,Z" "$image" sh -c '
set -eu
t0=$(date +%s)
tar -xzf /tmp/src.tar.gz
cd geng-*-src
echo "== $(. /etc/os-release && echo "$PRETTY_NAME"), glibc $(ldd --version | head -n 1 | sed "s/.* //")"
./build.sh
if [ -d /out ]; then cp compiler/app compiler/app.prev /out/; fi
t1=$(date +%s)
./build.sh install "$HOME/geng"
./build.sh check "$HOME/geng"
# the installed prefix, which is what a binary tarball would hold (§RL22)
if [ -d /out ]; then tar -C "$HOME" -czf /out/geng-install.tar.gz geng; fi
t2=$(date +%s)
echo "== build $((t1 - t0)) s, install and check $((t2 - t1)) s"
'
