#!/bin/bash
# m4-owned-pages.md §OP15: visiterm's core with D1035's rewrite applied
# (`rewrite.diff`: pages of `Bytes.Owned`, read through borrows), built as
# harness/bench builds it, with the in-place and drop reports on. It prints
# how many record updates the marks put in place and every drop the drop
# pass makes of a page, which is what §OP15 measured.
#
#   ./rewrite.sh DIR [VISITERM]     # DIR is made; VISITERM defaults to ~/prj/visiterm
#
# VISITERM must be at 60a4d07, the commit the diff is against.
set -e
here=$(cd "$(dirname "$0")" && pwd)
dir=$1
vis=${2:-$HOME/prj/visiterm}
mkdir -p "$dir/bench"
dir=$(cd "$dir" && pwd)
git -C "$vis" archive 60a4d07 vt | tar -x -C "$dir"
cp -r "$vis"/harness/bench/{geng.toml,geng.lock,src,build.sh} "$dir/bench/"
sed -i "s|path = \"../../vt\"|path = \"$dir/vt\"|" "$dir/bench/geng.toml"
(cd "$dir" && patch -s -p1 < "$here/rewrite.diff")
cd "$dir/bench"
rm -f "$dir/inplace.txt" "$dir/drops.txt"
GENG_DEP_ERRORS=1 GENG_INPLACE_REPORT="$dir/inplace.txt" GENG_DROP_REPORT="$dir/drops.txt" \
  systemd-run --user --scope -q -p MemoryMax=12G ./build.sh > "$dir/build.txt" 2>&1
echo "$(grep -c 'in place$' "$dir/inplace.txt") updates in place"
echo "drops of a page:"
awk -F'\t' '$4 ~ /^drop / && $4 ~ /owned/' "$dir/drops.txt" | sort -u
