#!/bin/bash
# The drift experiment's ground truth and materials: for the code as it is
# and each change, the Core report, the trace check and the explorer.
D=${D:-$(mktemp -d)}   # where the materials go
R=/home/gram/prj/geng-lang; C=$R/vendor/gren-lang/compiler; export PATH=$R/.devbox/nix/profile/default/bin:$PATH
P=/home/gram/prj/puritty; M=$P/app/src/RestoreMachine.geng
cp $M $D/RestoreMachine.base.geng
trap 'cp $D/RestoreMachine.base.geng $M' EXIT
tla=$(nix --extra-experimental-features 'nix-command flakes' build --no-link --print-out-paths github:NixOS/nixpkgs/c80073788adf88abfdc443465311f00e7a231600#tlaplus)
mkdir -p $D/reports $D/diffs $D/truth
for m in base m1 m2 m3 m4 m5; do
  cp $D/RestoreMachine.base.geng $M
  [ $m = base ] || python3 "$(dirname "$0")"/mutate.py $m $M || exit 1
  cp $M $D/RestoreMachine.$m.geng
  echo "-- $m" >> $M   # a change of its own, so it compiles and dumps
  rm -rf $D/ir-$m; mkdir -p $D/ir-$m
  (cd $P/app/tests && GENG_DUMP_IR=$D/ir-$m GENG_BIN=$C/geng GENG_STD=$R/std node $C/app make RestoreWalks --output=$D/rw.out >/dev/null 2>&1)
  sed -i '$d' $M
  python3 $R/harness/machine-report/machine_report.py $D/ir-$m/app.RestoreMachine.core $M next --place Pc --effect Op --outcome Outcome > $D/reports/$m.txt
  [ $m = base ] && continue
  diff -u --label RestoreMachine.geng --label RestoreMachine.geng $D/RestoreMachine.base.geng $M > $D/diffs/$m.code.diff
  diff -u --label report --label report $D/reports/base.txt $D/reports/$m.txt > $D/diffs/$m.report.diff
  python3 $P/harness/tla/traces.py $tla $D/work-$m > $D/truth/$m.traces.txt 2>&1
  (cd $P/app/tests && ./run.sh "Restore explored" 2>&1 | grep -A6 "=== FAIL\|passed" ) > $D/truth/$m.explorer.txt
done
