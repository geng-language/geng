"""m4-visiterm.md §VA36 RW: tr_rotate holds a held side of one 8-byte item in a
word, where two memcpy calls of a size known only at run time held it on the
stack; the memmove stays. In a kept build's copy of the runtime.
python3 -I rotate-word.py BUILD_DIR"""
import pathlib, sys

p = pathlib.Path(sys.argv[1]) / "geng_prim.h"
text = p.read_text()
old = "    char held[64];\n    if (front <= sizeof held) {\n"
new = """    char held[64];
    if (size == 8 && by == 1) {
        uint64_t word;
        memcpy(&word, run, 8);
        memmove(run, run + 8, back);
        memcpy(run + back, &word, 8);
    } else if (size == 8 && n - by == 1) {
        uint64_t word;
        memcpy(&word, run + front, 8);
        memmove(run + 8, run, front);
        memcpy(run, &word, 8);
    } else if (front <= sizeof held) {
"""
assert text.count(old) == 1, "geng_prim.h: tr_rotate not as it was"
p.write_text(text.replace(old, new))
