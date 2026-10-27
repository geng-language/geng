#!/usr/bin/env python3
"""A --debug-info build's runtime rewritten so that a builder's ownership
test is one compare of a key and one of its room (docs/m4-visiterm.md §VA25,
E3), the prototype of a fused test.

    python3 -I fused.py BUILD_DIR

The transient gains `key`, the nursery's epoch and the element's shape it was
last found to own its buffer for, and `room`, the buffer's length then. A
write whose shape and epoch match the key and that ends within the room goes
in place with no other test; any other is the test as it was, which sets the
key when it passes. A copy of the buffer and `toArray` clear it. Within one
epoch, everything the full test reads but the end stays as it was: `state` and
`link` change only where the key is cleared, the owner never, and a young
buffer stays young until the next minor collection, which moves the epoch.
Recompile the directory as README.md says.
"""
import os
import sys

build = sys.argv[1]


def sub(path, old, new):
    p = os.path.join(build, path)
    t = open(p).read()
    if t.count(old) != 1:
        sys.exit(f"{path}: not as expected: {old[:60]!r}")
    open(p, "w").write(t.replace(old, new))


sub("geng.h", """    uint16_t state;
    uint16_t epoch;
    void *owner;""", """    uint16_t state;
    uint16_t epoch;
    uint32_t key;
    int32_t room;
    void *owner;""")
sub("geng_prim.h", """    it->owner = &geng_main_thread;
    it->link = link;
    return it;""", """    it->key = 0;
    it->room = 0;
    it->owner = &geng_main_thread;
    it->link = link;
    return it;""")
sub("geng_prim.h", """GENG_TR_INLINE int geng_transient_owns(geng_transient *t, int32_t end, size_t size, int pointers) {
    if (t->state != GENG_TR_OWNER || t->owner != &geng_main_thread) return 0;""", """#ifdef GENG_NO_NURSERY
#define GENG_TR_KEY(size, pointers) ((uint32_t) ((size) << 1 | (pointers)))
#else
#define GENG_TR_KEY(size, pointers) (((uint32_t) geng_nursery_epoch << 8) | (uint32_t) ((size) << 1 | (pointers)))
#endif

static GENG_UNUSED int geng_transient_owns_slow(geng_transient *t, int32_t end, size_t size, int pointers);

GENG_TR_INLINE int geng_transient_owns(geng_transient *t, int32_t end, size_t size, int pointers) {
    if (__builtin_expect(t->key == GENG_TR_KEY(size, pointers) && end <= t->room, 1)) return 1;
    return geng_transient_owns_slow(t, end, size, pointers);
}

static GENG_UNUSED int geng_transient_owns_slow(geng_transient *t, int32_t end, size_t size, int pointers) {
    if (t->state != GENG_TR_OWNER || t->owner != &geng_main_thread) return 0;""")
sub("geng_prim.h", """    if (own->size != size || own->pointers != pointers || own->length < end) return 0;
#ifdef GENG_NO_NURSERY
    return 1;
#else""", """    if (own->size != size || own->pointers != pointers || own->length < end) return 0;
#ifdef GENG_NO_NURSERY
    t->key = GENG_TR_KEY(size, pointers);
    t->room = own->length;
    return 1;
#else""")
sub("geng_prim.h", """    return !pointers || t->epoch == geng_nursery_epoch || geng_young(own) || (size_t) own->length * size > GENG_TR_COPY_SEEN;
#endif
}""", """    if (!pointers || t->epoch == geng_nursery_epoch || geng_young(own) || (size_t) own->length * size > GENG_TR_COPY_SEEN) {
        t->key = GENG_TR_KEY(size, pointers);
        t->room = own->length;
        return 1;
    }
    return 0;
#endif
}""")
sub("geng_prim.h", """    t->link = fresh;
    geng_write_barrier(t, &t->link, fresh);
    t->state = GENG_TR_OWNER;""", """    t->link = fresh;
    geng_write_barrier(t, &t->link, fresh);
    t->key = 0;
    t->state = GENG_TR_OWNER;""")
sub("geng_prim.h", """        t->state = GENG_TR_FROZEN;
        geng_array_shrink(t->link, t->live);""", """        t->state = GENG_TR_FROZEN;
        t->key = 0;
        geng_array_shrink(t->link, t->live);""")
print("fused")
