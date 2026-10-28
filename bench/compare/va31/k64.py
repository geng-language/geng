"""m4-visiterm.md §VA31 K64: a transient's key and room 64 bits wide, so that a
store of an int32 cell cannot, by C's aliasing rules, change them, in a kept
build's copy of the runtime. python3 -I k64.py BUILD_DIR"""
import pathlib, sys

d = pathlib.Path(sys.argv[1])
h = d / "geng.h"
text = h.read_text()
old = "    uint32_t key;\n    int32_t room;\n"
assert text.count(old) == 1, "geng.h's transient is not as it was"
h.write_text(text.replace(old, "    uint64_t key;\n    int64_t room;\n"))
p = d / "geng_prim.h"
text = p.read_text()
for old, new in [
    ("#define GENG_TR_KEY(size, pointers) ((uint32_t) ((size) << 1 | (pointers)))",
     "#define GENG_TR_KEY(size, pointers) ((uint64_t) ((size) << 1 | (pointers)))"),
    ("#define GENG_TR_KEY(size, pointers) (((uint32_t) geng_nursery_epoch << 8) | (uint32_t) ((size) << 1 | (pointers)))",
     "#define GENG_TR_KEY(size, pointers) (((uint64_t) geng_nursery_epoch << 8) | (uint64_t) ((size) << 1 | (pointers)))"),
]:
    assert text.count(old) == 1, old
    text = text.replace(old, new)
p.write_text(text)
