#!/usr/bin/env bash
# Stage 0, the released compiler that builds the compiler in Geng
# (docs/m4-self-host.md §SH7, §SH11, Dnene185). compiler/stage0.env pins it.
#
#   scripts/stage0.sh dir                  # where stage 0 is looked for
#   scripts/stage0.sh check [DIR]          # is DIR the pinned stage 0?
#   scripts/stage0.sh fetch [DIR]          # download the release from GitHub, and
#                                          # install it, unless DIR has it already
#   scripts/stage0.sh install TARBALL DIR  # check the tarball, unpack it to DIR
#   scripts/stage0.sh tree-hash DIR        # the hash compiler/stage0.env pins
#
# Stage 0 is kept outside the tree: at $GENG_STAGE0 when that is set, and
# otherwise at /opt/geng-<version>. An install keeps the tarball unpacked and
# not the tarball, so a build checks the tree: the hash of every file's path,
# mode and contents, which the release's tarball, unpacked, has to give.
set -euo pipefail

here=$(dirname "$(realpath "$0")")
# shellcheck source=../compiler/stage0.env
. "$here/../compiler/stage0.env"

stage0_dir() {
  echo "${GENG_STAGE0:-/opt/geng-$STAGE0_VERSION}"
}

tree_hash() {
  (
    cd "$1"
    # Paths with their modes, then the contents, each in a stable order.
    find . \( -type f -o -type l \) -printf '%m %p\n' | LC_ALL=C sort
    find . -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum
  ) | sha256sum | cut -d' ' -f1
}

check() {
  local dir=$1
  if [ ! -x "$dir/bin/geng" ]; then
    echo "stage0: no Geng $STAGE0_VERSION at $dir. Download it from its GitHub release with" >&2
    echo "  scripts/stage0.sh fetch $dir" >&2
    echo "or point GENG_STAGE0 at where it is unpacked." >&2
    return 1
  fi
  local got
  got=$(tree_hash "$dir")
  if [ "$got" != "$STAGE0_TREE_SHA256" ]; then
    echo "stage0: $dir is not the pinned Geng $STAGE0_VERSION:" >&2
    echo "  its tree hashes to $got," >&2
    echo "  compiler/stage0.env pins $STAGE0_TREE_SHA256." >&2
    return 1
  fi
}

install() {
  local tarball=$1 dest=$2 got
  got=$(sha256sum "$tarball" | cut -d' ' -f1)
  if [ "$got" != "$STAGE0_TARBALL_SHA256" ]; then
    echo "stage0: $tarball hashes to $got, not the release's $STAGE0_TARBALL_SHA256" >&2
    return 1
  fi
  if [ -e "$dest" ]; then
    echo "stage0: $dest is already there; check it with scripts/stage0.sh check $dest" >&2
    return 1
  fi
  # Unpacked beside it and moved, so that an unpacking cut short leaves no DIR
  rm -rf "$dest.unpacking"
  mkdir -p "$dest.unpacking"
  tar -xJf "$tarball" -C "$dest.unpacking" --strip-components=1
  check "$dest.unpacking"
  mv "$dest.unpacking" "$dest"
  echo "stage0: Geng $STAGE0_VERSION is at $dest"
}

case "${1:-}" in
  dir)
    stage0_dir
    ;;
  check)
    check "${2:-$(stage0_dir)}"
    ;;
  tree-hash)
    tree_hash "${2:?scripts/stage0.sh tree-hash DIR}"
    ;;
  install)
    install "${2:?scripts/stage0.sh install TARBALL DIR}" "${3:?scripts/stage0.sh install TARBALL DIR}"
    ;;
  fetch)
    dest=${2:-$(stage0_dir)}
    if [ -e "$dest" ]; then
      check "$dest"
      echo "stage0: Geng $STAGE0_VERSION is at $dest already"
      exit 0
    fi
    work=$(mktemp -d)
    trap 'rm -rf "$work"' EXIT
    url=https://github.com/geng-language/geng/releases/download/v$STAGE0_VERSION/$STAGE0_TARBALL
    echo "stage0: $url"
    curl -fsSL --retry 3 -o "$work/$STAGE0_TARBALL" "$url"
    install "$work/$STAGE0_TARBALL" "$dest"
    ;;
  *)
    sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'
    exit 2
    ;;
esac
