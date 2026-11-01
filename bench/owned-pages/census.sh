#!/bin/bash
# The census of m4-owned-pages.md §OP3: visiterm's core with one builder
# field added to `Page`, which makes a page affine (D921, D922) and changes
# nothing else, built with the ownership checker on (D963). Every refusal
# is a place that copies, splits or keeps a page.
#
#   ./census.sh DIR [VISITERM]     # DIR is made; VISITERM defaults to ~/prj/visiterm
set -e
here=$(cd "$(dirname "$0")" && pwd)
dir=$1
vis=${2:-$HOME/prj/visiterm}
mkdir -p "$dir/bench"
dir=$(cd "$dir" && pwd)
cp -r "$vis/vt" "$dir/vt"
cp -r "$vis"/harness/bench/{geng.toml,geng.lock,src,build.sh} "$dir/bench/"
sed -i "s|path = \"../../vt\"|path = \"$dir/vt\"|" "$dir/bench/geng.toml"
(cd "$dir" && patch -p1 < "$here/affine-page.diff")
cd "$dir/bench"
systemd-run --user --scope -q -p MemoryMax=12G ./build.sh > "$dir/refusals.txt" 2>&1 || true
echo "$(grep -c -- '-- OWNERSHIP' "$dir/refusals.txt") refusals in $dir/refusals.txt"
