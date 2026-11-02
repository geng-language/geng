#!/bin/bash
# m4-owned-pages.md §OP21: visiterm's core-bench with dropOver's old page
# freed by hand in its C (three geng_bo_drop calls before Builder.set writes
# over it), GENG_EXP_DROPOVER=1 to turn them on, and the feed measured both
# ways on D902's 13 inputs.
#
#   ./dropover.sh DIR [VISITERM]   # VISITERM at a46a997; DIR is made
#
# The C names are the build's at visiterm a46a997 and the fork at 9cb38c60;
# another build may name them otherwise, and the patch then stops.
set -e
dir=$1; vis=${2:-$HOME/prj/visiterm}
mkdir -p "$dir/bench"; dir=$(cd "$dir" && pwd)
git -C "$vis" archive a46a997 vt | tar -x -C "$dir"
cp -r "$vis"/harness/bench/{geng.toml,geng.lock,src,build.sh} "$dir/bench/"
sed -i "s|path = \"../../vt\"|path = \"$dir/vt\"|" "$dir/bench/geng.toml"
(cd "$dir/bench" && GENG_DEP_ERRORS=1 systemd-run --user --scope -q -p MemoryMax=12G ./build.sh --debug-info > "$dir/build.txt" 2>&1)
B=$dir/bench/core-bench.native-build
python3 - "$B/program.c" <<'PY'
import sys
p = sys.argv[1]; s = open(p).read()
a = ("                        v__dn33_0121111112 = geng_new_geng_r_bytes_I4__rows_I4("
     "geng_t_v__dn28_012111111212100, geng_t_v__dn32_012111111212110);\n")
anchor = ("static void * g_github_ocom_sgilramir_svisiterm_hvt__Vt_oPages__dropOver"
          "(void *geng_self, void *v_back_P0) {")
if s.count(a) != 1 or s.count(anchor) != 1:
    sys.exit("dropover.sh: dropOver is not as it was; read program.c and change the strings")
s = s.replace(a, a + "                        if (exp_drop_over()) { struct geng_r_cols_I4__heads_P__plain_I4__runs_P__text_P *pg = v__dn27_0121111112120; geng_bo_drop(pg->f_text); geng_bo_drop(pg->f_heads); geng_bo_drop(pg->f_runs); }\n")
s = s.replace(anchor, "#include <stdlib.h>\nstatic int exp_drop_over(void) { static int v = -1; if (v < 0) { const char *e = getenv(\"GENG_EXP_DROPOVER\"); v = e && e[0] == '1'; } return v; }\n" + anchor)
open(p, "w").write(s)
PY
sh "$B/compile.sh" "$dir/core-bench-exp" > "$dir/cc.txt" 2>&1
E=$dir/core-bench-exp; V=$vis/.harness-work/perf/inputs
for f in "$V"/*.txt; do for m in 0 1; do
  t=$(for i in 1 2 3 4 5 6 7; do GENG_EXP_DROPOVER=$m setarch -R "$E" "$f" | sed 's/.* in \([0-9]*\) ms.*/\1/'; done | sort -n | sed -n 4p)
  faults=$(GENG_EXP_DROPOVER=$m perf stat -r 3 -x, -e page-faults setarch -R "$E" "$f" 2>&1 >/dev/null | cut -d, -f1)
  gcs=$(GENG_EXP_DROPOVER=$m GC_PRINT_STATS=1 setarch -R "$E" "$f" 2>&1 | grep -c 'Complete collection')
  rm -f "$dir/ns.txt"; GENG_EXP_DROPOVER=$m GENG_NURSERY_STATS="$dir/ns.txt" setarch -R "$E" "$f" > /dev/null
  rss=$(for i in 1 2 3; do GENG_EXP_DROPOVER=$m /usr/bin/time -f %M "$E" "$f" 2>&1 >/dev/null | tail -n 1; done | sort -n | sed -n 2p)
  printf "%-34s mode %s  %4s ms  faults %6s  full %s  heap %s KB  peak %s KB  freed %s KB\n" "$(basename "$f" .txt)" $m "$t" "$faults" "$gcs" \
    "$(awk '$1=="heap_bytes"{print int($2/1024)}' "$dir/ns.txt")" "$rss" "$(awk '$1=="dropped_owned_bytes"{print int($2/1024)}' "$dir/ns.txt")"
done; done
