#!/bin/sh
# The release gate (docs/releasing.md §RL22.4, Dgmk85): the binary tarball,
# unpacked into an empty directory in each of release/containers' images, with
# no network, a fresh home and nothing from this tree but release/session.sh,
# used as a user would. Run before a tag, on the tarball the tag will ship.
#
#   release/gate.sh path/to/geng-VERSION-linux-x64.tar.xz [noble|rhel8|rhel9 ...]
#
# Without images it runs in all three. In each:
#
# - the install: the tarball unpacks to geng-VERSION/, reached through a link
#   in a bin/ on PATH; the backend's libraries all resolve and are only the
#   ones every distribution has (glibc's, libstdc++, libgcc_s, libgmp);
# - release/session.sh geng VERSION: help, init, make, run, test, fmt, doc,
#   simulate, release and the package commands, on every runtime the image
#   can build (node, browser, native, BEAM), each held to what it should do.
#
# Each image's lines go to OUT/gate-IMAGE.log (OUT is $GENG_GATE_OUT, or a new
# directory under $TMPDIR, named at the end); the exit status is 1 if anything
# failed in any image.
set -eu
tarball=$(cd "$(dirname "${1:?the binary tarball}")" && pwd)/$(basename "$1")
shift
here=$(cd "$(dirname "$0")" && pwd)
name=$(basename "$tarball")
version=${name#geng-}
version=${version%%-linux-*}
case $version in
    [0-9]*.[0-9]*.[0-9]*) ;;
    *) echo "gate.sh: $name is not geng-VERSION-linux-ARCH.tar.xz" >&2; exit 2 ;;
esac
images=${*:-rhel8 rhel9 noble}
out=${GENG_GATE_OUT:-$(mktemp -d "${TMPDIR:-/tmp}/geng-gate.XXXXXX")}
mkdir -p "$out"
status=0

for image in $images; do
    podman image exists "geng-src-$image" ||
        podman build -q -t "geng-src-$image" -f "$here/containers/$image/Containerfile" "$here/containers"
    log=$out/gate-$image.log
    if podman run --rm --network=none --memory=16g --userns=keep-id \
        -e GENG_VERSION="$version" \
        -v "$tarball:/tmp/geng.tar.xz:ro,Z" -v "$here/session.sh:/tmp/session.sh:ro,Z" \
        "geng-src-$image" sh -c '
set -u
failed=0
ok() { echo "ok    $1"; }
bad() { echo "FAIL  $1"; failed=1; }
echo "== $(. /etc/os-release && echo "$PRETTY_NAME"), glibc $(ldd --version | head -n 1 | sed "s/.* //")"

# --- the install ---------------------------------------------------------------
mkdir opt bin
tar -xJf /tmp/geng.tar.xz -C opt
if [ "$(ls opt)" = "geng-$GENG_VERSION" ]; then ok "unpacks to geng-$GENG_VERSION/"; else bad "unpacks to $(ls opt), not geng-$GENG_VERSION/"; fi
ln -s "$HOME/opt/geng-$GENG_VERSION/bin/geng" bin/geng
PATH=$HOME/bin:$PATH
export PATH
backend=$HOME/opt/geng-$GENG_VERSION/lib/geng/bin/geng-backend
missing=$(ldd "$backend" | grep "not found" || true)
if [ -z "$missing" ]; then ok "the backend'"'"'s libraries all resolve"; else bad "the backend'"'"'s libraries: $missing"; fi
others=$(ldd "$backend" | awk "{print \$1}" | sed "s|.*/||" |
    grep -v -E "^(linux-vdso|ld-linux-x86-64|libc|libm|libdl|librt|libutil|libpthread|libstdc\+\+|libgcc_s|libgmp)\.so" || true)
if [ -z "$others" ]; then ok "the backend links only glibc, libstdc++, libgcc_s and libgmp"; else bad "the backend links $(echo $others)"; fi
for tool in node erl clang gcc valgrind; do
    if command -v "$tool" >/dev/null; then echo "      $tool: $(command -v "$tool")"; else echo "      $tool: none"; fi
done

# --- a user'"'"'s session ----------------------------------------------------------
sh /tmp/session.sh geng "$GENG_VERSION" || failed=1
exit $failed
' >"$log" 2>&1; then
        verdict=pass
    else
        verdict=FAIL
        status=1
    fi
    # grep -c exits 1 when it counts none
    count() { grep -c "$1" "$log" || true; }
    line="$image: $verdict, $(count '^ok') ok, $(count '^FAIL') failed, $(count '^skip') skipped"
    echo "$line"
    grep -E '^(FAIL|skip)' "$log" | sed 's/^/    /' || true
done

echo
echo "geng $version: $(if [ "$status" = 0 ]; then echo "the gate passes"; else echo "the gate FAILS"; fi); logs in $out"
exit $status
