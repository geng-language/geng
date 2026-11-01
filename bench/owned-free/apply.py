#!/usr/bin/env python3
"""Puts exp_free.inc's call into a kept core-bench build's program.c, right
after resizeScreen's call of rebuild (m4-free.md §FR3). The names are the
emitted C's at visiterm 2078fc4 and geng-lang c3889591; another build may
name them otherwise, and this script then stops rather than guess.

  apply.py BUILD_DIR      # core-bench.native-build, from build.sh --debug-info
"""
import shutil, sys
from pathlib import Path

d = Path(sys.argv[1])
shutil.copy(Path(__file__).parent / "exp_free.inc", d / "exp_free.inc")
p = d / "program.c"
s = p.read_text()
anchor = ('#line 143 "github.com/gilramir/visiterm-vt/Vt/Resize.geng"\n'
          'static void * g_github_ocom_sgilramir_svisiterm_hvt__Vt_oResize__resizeScreen(void *geng_self')
call = ('void *v_built_11111110 = g_github_ocom_sgilramir_svisiterm_hvt__Vt_oResize__rebuild(NULL, v_cols_P3, v_rows_P4, '
        'v_flow_1111110, ((struct geng_r_clusters_P__flow_P__pages_P *) v_made_111110)->f_clusters, geng_h_111111104, geng_h_111111105);\n')
if s.count(anchor) != 1 or s.count(call) != 1:
    sys.exit("apply.py: resizeScreen or its call of rebuild is not where it was; read program.c and change the two strings")
s = s.replace(anchor, '#include "exp_free.inc"\n' + anchor)
s = s.replace(call, call + "    exp_after_resize(v_s_P8, v_pages_10, v_built_11111110);\n")
p.write_text(s)
