#!/usr/bin/env python3
"""A --debug-info build of the probe with V3 (variants/v3-physical-page.patch),
its C rewritten so that `physCells` appends a row's run to the page's builder
of cells without the `Array` that `Builder.slice` makes: §VA23's prototype of
(a), a primitive appending a run of one builder to another.

    python3 -I append_run.py BUILD_DIR

Recompile the directory as README.md says. The helper clamps the run to the
source's length as `Builder.slice` does, and passes the barrier as
`tr_set_array` does.
"""
import re, sys
p = sys.argv[1] + '/program.c'
t = open(p).read()
helper = '''
static inline void *geng_proto_append_run(void *dst, void *src, int32_t from, int32_t to) {
    geng_transient *s = src;
    if (from < 0) from = 0;
    if (to > s->live) to = s->live;
    int32_t n = to - from;
    if (n <= 0) return dst;
    geng_transient *t = dst;
    int32_t index = t->live;
    size_t size = ((geng_array *) s->link)->size;
    geng_array *buffer = geng_transient_run(t, index, n, size, ((geng_array *) s->link)->pointers);
    char *at = GENG_ITEMS(buffer) + (size_t) index * size;
    memcpy(at, GENG_ITEMS((geng_array *) s->link) + (size_t) from * size, (size_t) n * size);
    geng_array_written(buffer, at, n);
    return t;
}
'''
i = t.index('\nGENG_UNUSED static')
t = t[:i] + helper + t[i:]
body_start = t.index('\nstatic void * g_app__Hot__physCells(void') + 1
body_end = t.index('\n}\n', body_start)
body = t[body_start:body_end]
m = re.search(r'void \*(v__\w+) = g_core__Array_oBuilder__slice_dkI4\(NULL, INT32_C\(0\), (v__\w+), (v__\w+)\);', body)
sl, ext, row = m.groups()
body = body.replace(m.group(0), f'void *{sl} = NULL;')
m2 = re.search(r'(geng_t_\w+) = geng_prim_tr_set_array\((v_cells_\w+), (v__\w+), ' + sl + r'\);', body)
body = body.replace(m2.group(0), f'{m2.group(1)} = geng_proto_append_run({m2.group(2)}, {row}, INT32_C(0), {ext});')
t = t[:body_start] + body + t[body_end:]
open(p, 'w').write(t)
print('rewritten')
