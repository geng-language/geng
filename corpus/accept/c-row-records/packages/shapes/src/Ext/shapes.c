/* `Shapes`: rows that read and make records only through geng_rows.h's
 * makers and readers (geng-lang Dnene146). */

#include <string.h>
#include "geng.h"
#include "geng_rows.h"

int32_t shapes_area(void *p) { return geng_Shapes_Point_x(p) * geng_Shapes_Point_y(p); }

/* The point's x and y, the text's length, the weight and whether it is
 * shown, each in a decimal place of its own. */
int32_t shapes_describe(void *l) {
    void *at = geng_Shapes_Label_at(l);
    geng_bytes *t = geng_Shapes_Label_text(l);
    return (geng_Shapes_Label_shown(l) == geng_true ? 10000 : 0) + geng_Shapes_Point_x(at) * 1000
        + geng_Shapes_Point_y(at) * 100 + t->length * 10 + (int32_t) geng_Shapes_Label_weight(l);
}

/* Ten for each byte of SQL, and one for each parameter. */
int32_t shapes_total(void *items) {
    geng_array *a = items;
    int32_t n = 0;
    for (int32_t k = 0; k < a->length; k++) {
        void *it = ((void **) geng_array_items(a))[k];
        n += ((geng_bytes *) geng_rec2_params_Array_Bytes_sql_Bytes_sql(it))->length * 10;
        n += ((geng_array *) geng_rec2_params_Array_Bytes_sql_Bytes_params(it))->length;
    }
    return n;
}

static geng_bytes *bytes_of(const char *s) {
    size_t n = strlen(s);
    geng_bytes *b = geng_alloc_atomic(sizeof *b + n, GENG_HEADER_BYTES(sizeof *b + n));
    b->length = (int32_t) n;
    b->pad = 0;
    b->data = (uint8_t *) (b + 1);
    b->buffer = NULL;
    b->block = NULL;
    memcpy(b->data, s, n);
    return b;
}

void *shapes_make(int32_t n) {
    return geng_Shapes_Label_new(geng_Shapes_Point_new(n, n * 2), n % 2 ? geng_true : geng_false, bytes_of("made in C"), 0.5);
}

geng_cancel shapes_later(int32_t n, geng_wait *wait) {
    geng_succeed(wait, geng_slot_P(geng_Shapes_Point_new(n, -n)));
    return (geng_cancel) {0};
}

/* Box's `old` has its reader; `new` and the maker have none. */
int32_t shapes_opaque(void *b) { return geng_Shapes_Box_old(b); }
