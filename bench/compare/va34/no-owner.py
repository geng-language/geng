"""m4-visiterm.md §VA34: the handle without its `owner` field, which is
`&geng_main_thread` in every handle today (§N7.1 keeps it for threads; a
thread's number would fit in `state`'s spare bits). Alone (NOOWN, a body of
24 bytes), or after items-moved.py (RG, `items` in its place, 32 bytes as
today), its argument passed on: `--moved` and `--writes`. In a kept build's
copy of the runtime. python3 -I no-owner.py BUILD_DIR [--moved [--writes]]"""
import pathlib, runpy, sys

d = pathlib.Path(sys.argv[1])
moved = "--moved" in sys.argv[2:]
writes = "--writes" in sys.argv[2:]
here = pathlib.Path(__file__)
if moved:
    sys.argv = [sys.argv[0], str(d), *(["--writes"] if writes else [])]
    runpy.run_path(str(here.with_name("items-moved.py")), run_name="__main__")


def edit(name, old, new):
    p = d / name
    text = p.read_text()
    assert text.count(old) == 1, f"{name}: not as it was: {old[:60]!r}"
    p.write_text(text.replace(old, new))


edit("geng.h", "    void *owner;\n    void *link;\n", "    void *link;\n")
edit("geng_prim.h", "    it->owner = &geng_main_thread;\n", "")
edit("geng_prim.h", "    t->owner = &geng_main_thread;\n", "")
edit("geng_prim.h", "    if (t->state != GENG_TR_OWNER || t->owner != &geng_main_thread) return 0;",
     "    if (t->state != GENG_TR_OWNER) return 0;")
edit("geng_prim.h", "    if (t->state == GENG_TR_OWNER && t->owner == &geng_main_thread) {",
     "    if (t->state == GENG_TR_OWNER) {")
if moved:
    edit("geng.h", "    sizeof(geng_transient), 3, offsetof(geng_transient, owner), offsetof(geng_transient, link),\n",
         "    sizeof(geng_transient), 2, offsetof(geng_transient, link),\n")
else:
    edit("geng_prim.h", "GENG_HEADER_WORDS(geng_transient) | GENG_HEADER_POINTER(geng_transient, owner) |\n",
         "GENG_HEADER_WORDS(geng_transient) |\n")
