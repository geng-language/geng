"""m4-visiterm.md §VA32 RC: an exact array's items found from its address, by a
branch on its form that the CPU predicts, rather than by a load of its data
pointer that the next load waits on; a view's or a buffer's still by the
pointer. In a kept build's copy of the runtime. python3 -I items-inline.py BUILD_DIR"""
import pathlib, sys

h = pathlib.Path(sys.argv[1]) / "geng.h"
text = h.read_text()
old = "#define GENG_ITEMS(a) (((geng_array *) (a))->data)\n"
new = """static inline __attribute__((always_inline)) char *geng_items_of(const void *a) {
    const geng_array *x = a;
    if (__builtin_expect(x->form != 0, 0)) {
        __asm__ volatile("" ::: "memory");
        return (char *) x->data;
    }
    return (char *) x + sizeof(geng_array);
}
#define GENG_ITEMS(a) geng_items_of(a)
"""
assert text.count(old) == 1, "geng.h's GENG_ITEMS is not as it was"
assert "#define GENG_ARRAY_EXACT 0" in text
h.write_text(text.replace(old, new))
