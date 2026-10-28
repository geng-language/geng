"""m4-visiterm.md §VA34 RF: the bound form of items-cached.py made sound, the
nursery's collector moving the handle's items pointer with its buffer. The
handle's header is a LAYOUT whose table names `owner` and `link` and marks
`items` with bit 2 as an interior pointer of the field before it, which
`scan` takes again from that field once it is forwarded (a view's from its
block, since the view's copy may not be scanned yet). An old handle given a
young buffer is remembered whole, as a large object is, not by its slot,
since a remembered slot is forwarded alone. With `--writes`, a set takes the
items from the handle too. In a kept build's copy of the runtime.
python3 -I items-moved.py BUILD_DIR [--writes]"""
import pathlib, runpy, sys

d = pathlib.Path(sys.argv[1])
writes = "--writes" in sys.argv[2:]
sys.argv = [sys.argv[0], str(d), "--bound", *(["--writes"] if writes else [])]
runpy.run_path(str(pathlib.Path(__file__).with_name("items-cached.py")), run_name="__main__")


def edit(name, old, new):
    p = d / name
    text = p.read_text()
    assert text.count(old) == 1, f"{name}: not as it was: {old[:60]!r}"
    p.write_text(text.replace(old, new))


# The handle's LAYOUT table, and the whole-object remembering the barrier uses.
edit("geng.h", "extern uint64_t geng_minors;\n",
     "extern uint64_t geng_minors;\n"
     "static const uint32_t geng_transient_layout[] __attribute__((aligned(8))) = {\n"
     "    sizeof(geng_transient), 3, offsetof(geng_transient, owner), offsetof(geng_transient, link),\n"
     "    offsetof(geng_transient, items) | 4};\n"
     "void geng_remember_object(void *object, geng_header header);\n")
edit("geng_prim.h",
     "    geng_transient *it = geng_alloc(sizeof *it, GENG_HEADER_WORDS(geng_transient) | GENG_HEADER_POINTER(geng_transient, owner) |\n"
     "                                                    GENG_HEADER_POINTER(geng_transient, link));\n",
     "    geng_transient *it = geng_alloc(sizeof *it, GENG_HEADER_LAYOUT(geng_transient_layout));\n")
edit("geng_prim.h", "    geng_write_barrier(t, &t->link, fresh);\n",
     "#ifndef GENG_NO_NURSERY\n"
     "    if (geng_young(fresh) && !geng_young(t)) geng_remember_object(t, GENG_HEADER_LAYOUT(geng_transient_layout));\n"
     "#endif\n")

edit("geng.c", "void geng_remember(void *object, void *slot) { PUSH(N.slots, ((old_slot) {object, slot})); }\n",
     "void geng_remember(void *object, void *slot) { PUSH(N.slots, ((old_slot) {object, slot})); }\n"
     "void geng_remember_object(void *object, geng_header header) { PUSH(N.remembered, ((old_object) {object, header})); }\n")

# scan: an interior entry, after the pointer field it is interior to.
edit("geng.c",
     """            uint32_t at = table[2 + i];
            if (at & 1) {""",
     """            uint32_t at = table[2 + i];
            if (at & 4) {
                geng_array *link = *(geng_array **) (object + (at & ~(uint32_t) 7) - 8);
                char *items;
                if (link->form == GENG_ARRAY_VIEW && geng_young(((geng_array_view *) link)->block)) {
                    char *was = (char *) ((geng_array_view *) link)->block;
                    items = (char *) forward(was) + (link->data - was);
                } else {
                    items = link->data;
                }
                *(char **) (object + (at & ~(uint32_t) 7)) = items;
                continue;
            }
            if (at & 1) {""")
