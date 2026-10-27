#!/usr/bin/env python3
"""A --debug-info build's C rewritten so that a write of a pointer the slot
already holds is skipped, with its barrier (docs/m4-visiterm.md §VA21, U3 and
U4). Sound: a slot that holds the value already is accounted for, the
collector having seen it or remembered it when it was written.

    python3 -I same_value.py BUILD_DIR

U3, in program.c: each in-place record update's pointer field, `o->f = v;`
and the `geng_write_barrier(o, &o->f, ...)` after it, becomes
`if (o->f != v) { o->f = v; geng_write_barrier(o, &o->f, v); }`.
U4, in geng_prim.h: `tr_set` of a pointer the same, so that `Builder.update`
putting a row back where it came from writes nothing.

Recompile the directory as bench/core-survey/README.md says.
"""
import os
import re
import sys

build = sys.argv[1]

path = os.path.join(build, "program.c")
lines = open(path).read().split("\n")
barrier = re.compile(r"^(\s*)geng_write_barrier\((geng_u_\w+), &\2->(f_\w+), \(void \*\) \2->\3\);$")
n = 0
for i, s in enumerate(lines):
    m = barrier.match(s)
    if not m:
        continue
    indent, obj, field = m.groups()
    store = re.compile(r"^(\s*)" + re.escape(obj) + "->" + field + r" = (\w+);$")
    for j in range(i - 1, max(0, i - 6), -1):
        ms = store.match(lines[j])
        if ms:
            v = ms.group(2)
            lines[j] = f"{ms.group(1)}if ({obj}->{field} != {v}) {{ {obj}->{field} = {v}; geng_write_barrier({obj}, &{obj}->{field}, (void *) {v}); }}"
            lines[i] = indent + ";"
            n += 1
            break
open(path, "w").write("\n".join(lines))
print(f"program.c: {n} in-place pointer writes")

path = os.path.join(build, "geng_prim.h")
text = open(path).read()
old = """        T *slot = (T *) GENG_ITEMS(buffer) + i;                                                              \\
        *slot = v;                                                                                           \\
        GENG_BARRIER_##S(buffer, slot, v);                                                                   \\
        return t;                                                                                            \\
    }                                                                                                        \\
    static inline void *geng_prim_tr_fill_##S"""
new = """        T *slot = (T *) GENG_ITEMS(buffer) + i;                                                              \\
        if (!(POINTERS) || *(void **) slot != *(void **) &v) { *slot = v; GENG_BARRIER_##S(buffer, slot, v); } \\
        return t;                                                                                            \\
    }                                                                                                        \\
    static inline void *geng_prim_tr_fill_##S"""
if text.count(old) != 1:
    sys.exit("geng_prim.h: tr_set not as expected")
open(path, "w").write(text.replace(old, new))
print("geng_prim.h: tr_set of a pointer")
