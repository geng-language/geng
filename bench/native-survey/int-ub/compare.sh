#!/usr/bin/env bash
# Machine code for wrap.c under three regimes, per compiler:
#   ub     plain signed C, no -fwrapv   (what A6 forbids: overflow is UB)
#   wrapv  plain signed C, -fwrapv
#   uns    unsigned casts, no -fwrapv   (the spike kernel's style)
# and whether wrapv and uns give byte-identical functions.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../.." && pwd)
W=$REPO/.harness-work/native-survey/int-ub
MEM="systemd-run --user --scope -p MemoryMax=8G -q"
mkdir -p "$W"
fns="i32_add i32_sub i32_mul i32_neg i64_add i64_sub i64_mul i64_neg succ_gt twice_half loop_sum"
dis() { objdump -d --no-show-raw-insn "$1" | awk -v f="<$2>:" '$2==f{p=1;next} p&&/^$/{exit} p{sub(/^ *[0-9a-f]+:\t/,""); print}'; }
for cc in gcc clang; do
  $MEM $cc -std=c11 -O2 -c -DSTYLE_WRAPV -o "$W/wrap.$cc.ub.o" "$HERE/wrap.c"
  $MEM $cc -std=c11 -O2 -c -DSTYLE_WRAPV -fwrapv -o "$W/wrap.$cc.wrapv.o" "$HERE/wrap.c"
  $MEM $cc -std=c11 -O2 -c -o "$W/wrap.$cc.uns.o" "$HERE/wrap.c"
  echo "== $cc -O2: instructions per function (ub / wrapv / uns), and wrapv==uns?"
  for f in $fns; do
    a=$(dis "$W/wrap.$cc.ub.o" $f | wc -l); b=$(dis "$W/wrap.$cc.wrapv.o" $f | wc -l); c=$(dis "$W/wrap.$cc.uns.o" $f | wc -l)
    same=no; [ "$(dis "$W/wrap.$cc.wrapv.o" $f)" = "$(dis "$W/wrap.$cc.uns.o" $f)" ] && same=yes
    same_ub=no; [ "$(dis "$W/wrap.$cc.ub.o" $f)" = "$(dis "$W/wrap.$cc.uns.o" $f)" ] && same_ub=yes
    printf "  %-11s %3s %3s %3s  wrapv==uns:%-3s ub==uns:%s\n" $f $a $b $c $same $same_ub
  done
  echo "  succ_gt under ub:";   dis "$W/wrap.$cc.ub.o" succ_gt | sed 's/^/    /'
  echo "  succ_gt under uns:";  dis "$W/wrap.$cc.uns.o" succ_gt | sed 's/^/    /'
done
