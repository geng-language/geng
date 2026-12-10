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

/* A Shape's area, by its tag and its fields' readers. */
int32_t shapes_shape_area(void *s) {
    switch (geng_Shapes_Shape_tag(s)) {
    case geng_Shapes_Shape_Circle: return (int32_t) (3 * geng_Shapes_Shape_Circle_0(s) * geng_Shapes_Shape_Circle_0(s));
    case geng_Shapes_Shape_Rect: return geng_Shapes_Shape_Rect_w(s) * geng_Shapes_Shape_Rect_h(s);
    case geng_Shapes_Shape_Empty: return 0;
    default: return -1;
    }
}

void *shapes_make_shape(int32_t n) {
    if (n == 0) return geng_Shapes_Shape_Empty_new();
    if (n < 0) return geng_Shapes_Shape_Circle_new((double) -n);
    return geng_Shapes_Shape_Rect_new(n + 1, n); /* h, then w: alphabetical */
}

int32_t shapes_color_code(int32_t c) {
    return c == geng_Shapes_Color_Red ? 100 : c == geng_Shapes_Color_Green ? 200 : c == geng_Shapes_Color_Blue ? 300 : -1;
}

int32_t shapes_color_of(int32_t n) { return n == 1 ? geng_Shapes_Color_Green : geng_Shapes_Color_Blue; }

int32_t shapes_unwrap(void *w) {
    return geng_Shapes_Wrap_tag(w) == geng_Shapes_Wrap_Wrap ? geng_Shapes_Wrap_Wrap_0(w) : -1;
}

/* Maybe Point's Just holds the point: flat is a constructor whose declared
 * field is a record (D522), and Just's is a type variable. */
int32_t shapes_maybe_x(void *m) {
    return geng_Maybe_Shapes_Point_tag(m) == geng_Maybe_Shapes_Point_Just ? geng_Shapes_Point_x(geng_Maybe_Shapes_Point_Just_0(m)) : -1;
}

void *shapes_just_point(int32_t n) {
    return n > 0 ? geng_Maybe_Shapes_Point_Just_new(geng_Shapes_Point_new(n, n + 1)) : geng_Maybe_Shapes_Point_Nothing_new();
}
