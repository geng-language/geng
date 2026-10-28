"""m4-visiterm.md §VA27 R1: `tr_fill` always inlined, as `tr_set` is, in a
kept build's copy of the runtime. python3 -I fill-inline.py BUILD_DIR"""
import pathlib, sys

h = pathlib.Path(sys.argv[1]) / "geng_prim.h"
text = h.read_text()
old = "static inline void *geng_prim_tr_fill_##S("
assert text.count(old) == 1, "geng_prim.h's tr_fill is not where it was"
h.write_text(text.replace(old, "GENG_TR_INLINE void *geng_prim_tr_fill_##S("))
