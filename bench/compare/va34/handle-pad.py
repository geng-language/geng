"""m4-visiterm.md §VA34 PAD: RD's control, the handle 16 bytes longer, as
RD's two fields make it, and nothing reads them; with `8` the handle 8
bytes longer, as the bound's one field makes it. In a kept build's copy of
the runtime. python3 -I handle-pad.py BUILD_DIR [8]"""
import pathlib, sys

h = pathlib.Path(sys.argv[1]) / "geng.h"
text = h.read_text()
old = "    void *owner;\n    void *link;\n} geng_transient;\n"
assert text.count(old) == 1, "geng.h's geng_transient is not as it was"
pad = "    char *pad0;\n" if sys.argv[2:] == ["8"] else "    char *pad0;\n    uint64_t pad1;\n"
h.write_text(text.replace(old, "    void *owner;\n    void *link;\n" + pad + "} geng_transient;\n"))
