"""m4-visiterm.md §VA31 SAME: a set of a pointer into a builder that already
holds it there stores nothing and makes no ownership test, as when
`Builder.update` puts back the row it took out. The buffer's shape is checked
first, so the slot is read as what it holds; the index is in range, as the Geng
code before the primitive has checked. python3 -I same.py BUILD_DIR"""
import pathlib, sys

p = pathlib.Path(sys.argv[1]) / "geng_prim.h"
text = p.read_text()
old = """    GENG_TR_INLINE void *geng_prim_tr_set_##S(void *transient, int32_t i, T v) {                             \\
        geng_transient *t = transient;                                                                       \\
"""
new = """    GENG_TR_INLINE void *geng_prim_tr_set_##S(void *transient, int32_t i, T v) {                             \\
        geng_transient *t = transient;                                                                       \\
        if (POINTERS) {                                                                                      \\
            geng_array *held = t->link;                                                                      \\
            if (held->size == sizeof(T) && held->pointers && ((T *) GENG_ITEMS(held))[i] == v) return t;    \\
        }                                                                                                    \\
"""
assert text.count(old) == 1, "geng_prim.h's tr_set is not as it was"
p.write_text(text.replace(old, new))
