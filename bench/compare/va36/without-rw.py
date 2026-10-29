"""m4-visiterm.md §VA36: tr_rotate as it was before D1015, its held side always
on the stack. In a kept build's copy of the runtime.
python3 -I without-rw.py BUILD_DIR"""
import pathlib, sys

p = pathlib.Path(sys.argv[1]) / "geng_prim.h"
text = p.read_text()
start = text.index("    if (size == 8 && by == 1) {\n")
end = text.index("    } else if (front <= sizeof held) {\n")
p.write_text(text[:start] + "    if (front <= sizeof held) {\n" + text[end + len("    } else if (front <= sizeof held) {\n"):])
