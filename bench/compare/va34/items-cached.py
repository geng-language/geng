"""m4-visiterm.md §VA34 RD: a builder's handle keeps its buffer's items
pointer beside the buffer, with the count of minor collections it was taken
in, and a read trusts it only while that count is current, since nothing
moves between two collections; otherwise it takes it again from the buffer.
The collector is not changed. With `--writes`, a set or push whose ownership
test passes by its key does the same. In a kept build's copy of the runtime.
With `--bound`, the handle keeps only the items pointer, 8 bytes, which
leaves it in Boehm's 48-byte class, and a read trusts it with no check: the
read path of a collector that moves the pointer with the buffer, a bound,
unsound here, since this collector does not.
python3 -I items-cached.py BUILD_DIR [--writes] [--bound]"""
import pathlib, sys

d = pathlib.Path(sys.argv[1])
writes = "--writes" in sys.argv[2:]
bound = "--bound" in sys.argv[2:]


def edit(name, old, new):
    p = d / name
    text = p.read_text()
    assert text.count(old) == 1, f"{name}: not as it was: {old[:60]!r}"
    p.write_text(text.replace(old, new))


# The handle's two new fields, and the 64-bit count, which does not wrap.
edit("geng.h", "    void *owner;\n    void *link;\n} geng_transient;\n",
     "    void *owner;\n    void *link;\n    char *items;\n"
     + ("" if bound else "    uint64_t items_at;\n") + "} geng_transient;\n"
     "extern uint64_t geng_minors;\n")
edit("geng.c", "uint16_t geng_nursery_epoch;\n", "uint16_t geng_nursery_epoch;\nuint64_t geng_minors = 1;\n")
edit("geng.c", "    geng_nursery_epoch++;\n", "    geng_nursery_epoch++;\n    geng_minors++;\n")

# Wherever `link` is written, the items are taken with it.
edit("geng_prim.h", "    it->link = link;\n    return it;\n",
     "    it->link = link;\n    it->items = GENG_ITEMS(link);\n" + ("" if bound else "    it->items_at = geng_minors;\n") + "    return it;\n")
edit("geng_prim.h", "    t->link = fresh;\n    geng_write_barrier(t, &t->link, fresh);\n",
     "    t->link = fresh;\n    t->items = GENG_ITEMS(fresh);\n" + ("" if bound else "    t->items_at = geng_minors;\n")
     + "    geng_write_barrier(t, &t->link, fresh);\n")

if bound:
    helper = """static inline __attribute__((always_inline)) char *geng_tr_items(geng_transient *t) {
    return t->items;
}

/* The primitives that take or give an element"""
else:
    helper = """static inline __attribute__((always_inline)) char *geng_tr_items(geng_transient *t) {
    if (__builtin_expect(t->items_at == geng_minors, 1)) return t->items;
    char *items = GENG_ITEMS((geng_array *) t->link);
    t->items = items;
    t->items_at = geng_minors;
    return items;
}

/* The primitives that take or give an element"""
edit("geng_prim.h", "/* The primitives that take or give an element", helper)

edit("geng_prim.h",
     "        return ((T *) GENG_ITEMS((geng_array *) ((geng_transient *) transient)->link))[i];",
     "        return ((T *) geng_tr_items((geng_transient *) transient))[i];")

if writes:
    # The key passed means the buffer is the handle's as it stands, so the
    # items are its; the barrier still needs the buffer.
    edit("geng_prim.h",
         "        geng_array *buffer = geng_transient_writable(t, t->live, sizeof(T), POINTERS);                       \\\n"
         "        T *slot = (T *) GENG_ITEMS(buffer) + i;                                                              \\\n"
         "        GENG_STORE_##S(buffer, slot, v);",
         "        geng_array *buffer = geng_transient_writable(t, t->live, sizeof(T), POINTERS);                       \\\n"
         "        T *slot = (T *) geng_tr_items(t) + i;                                                                \\\n"
         "        GENG_STORE_##S(buffer, slot, v);")
