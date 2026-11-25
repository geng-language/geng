/* `harness/beam-prim-diff/gen.js`'s rows through `geng_prim.h`
 * (docs/m3-native.md §NA22; `beam-prim-diff`'s README is the method).
 *
 * `gen.js` runs the JavaScript the JS backend emits for each numeric
 * primitive, as `GENG_DUMP_PRIM_JS` writes it (docs/m2-beam.md §BM34), over
 * edge values; this reads its table, applies the C
 * primitive of the same name to the decoded arguments and compares. It exits
 * 0 when every row of every primitive the kernel has agrees, and prints the
 * first twenty disagreements otherwise. A row for a primitive the kernel does
 * not have yet is counted and named, not failed: step 5 lands a group at a
 * time, as §BM19.5–§BM19.10 did.
 *
 * A primitive's C signature is its shapes, so a `UInt32` travels in an
 * `int32_t`; the table below says each argument's and each result's Geng type,
 * which is how a value is decoded into its storage and printed back.
 */

#define GENG_TRUE 0
#define GENG_FALSE 1

#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "geng_prim.h"

typedef enum { T_I32, T_U32, T_I64, T_U64, T_I8, T_U8, T_I16, T_U16, T_F64, T_F32, T_B, T_S, T_A, T_BIG } ty;

typedef union {
    int32_t i32;
    int64_t i64;
    int8_t i8;
    int16_t i16;
    double f64;
    float f32;
    void *p;
} val;

/* The union member each Geng type is stored in. */
#define F_I32 i32
#define F_U32 i32
#define F_B i32
#define F_I64 i64
#define F_U64 i64
#define F_I8 i8
#define F_U8 i8
#define F_I16 i16
#define F_U16 i16
#define F_F64 f64
#define F_F32 f32
#define F_S p
#define F_A p
#define F_BIG p

/* Every primitive the kernel has, with its Geng types: X1(name, arg, result)
 * and X2(name, arg, arg, result). */
#define PRIMS(X1, X2) \
    X2(i32_add, I32, I32, I32) X2(i32_sub, I32, I32, I32) X2(i32_mul, I32, I32, I32) X1(i32_neg, I32, I32) \
    X2(i32_div, I32, I32, I32) X2(i32_rem, I32, I32, I32) X2(i32_eq, I32, I32, B) X2(i32_lt, I32, I32, B) \
    X2(i32_and, I32, I32, I32) X2(i32_or, I32, I32, I32) X2(i32_xor, I32, I32, I32) X1(i32_not, I32, I32) \
    X2(i32_shl, I32, I32, I32) X2(i32_shr, I32, I32, I32) X2(i32_ushr, I32, I32, I32) X1(i32_clz, I32, I32) X1(i32_popcnt, I32, I32) \
    X2(i64_add, I64, I64, I64) X2(i64_sub, I64, I64, I64) X2(i64_mul, I64, I64, I64) X1(i64_neg, I64, I64) \
    X2(i64_div, I64, I64, I64) X2(i64_rem, I64, I64, I64) X2(i64_eq, I64, I64, B) X2(i64_lt, I64, I64, B) \
    X2(i64_and, I64, I64, I64) X2(i64_or, I64, I64, I64) X2(i64_xor, I64, I64, I64) X1(i64_not, I64, I64) \
    X2(i64_shl, I64, I32, I64) X2(i64_shr, I64, I32, I64) X2(i64_ushr, I64, I32, I64) X1(i64_popcnt, I64, I64) \
    X2(u32_add, U32, U32, U32) X2(u32_sub, U32, U32, U32) X2(u32_mul, U32, U32, U32) X1(u32_neg, U32, U32) \
    X2(u32_div, U32, U32, U32) X2(u32_rem, U32, U32, U32) X2(u32_eq, U32, U32, B) X2(u32_lt, U32, U32, B) \
    X2(u32_and, U32, U32, U32) X2(u32_or, U32, U32, U32) X2(u32_xor, U32, U32, U32) X1(u32_not, U32, U32) \
    X2(u32_shl, U32, I32, U32) X2(u32_ushr, U32, I32, U32) X1(u32_popcnt, U32, U32) \
    X2(u64_add, U64, U64, U64) X2(u64_sub, U64, U64, U64) X2(u64_mul, U64, U64, U64) X1(u64_neg, U64, U64) \
    X2(u64_div, U64, U64, U64) X2(u64_rem, U64, U64, U64) X2(u64_eq, U64, U64, B) X2(u64_lt, U64, U64, B) \
    X2(u64_and, U64, U64, U64) X2(u64_or, U64, U64, U64) X2(u64_xor, U64, U64, U64) X1(u64_not, U64, U64) \
    X2(u64_shl, U64, I32, U64) X2(u64_ushr, U64, I32, U64) X1(u64_popcnt, U64, U64) \
    X2(f64_add, F64, F64, F64) X2(f64_sub, F64, F64, F64) X2(f64_mul, F64, F64, F64) X2(f64_div, F64, F64, F64) \
    X1(f64_neg, F64, F64) X1(f64_abs, F64, F64) X1(f64_sqrt, F64, F64) X1(f64_floor, F64, F64) \
    X1(f64_ceil, F64, F64) X1(f64_trunc, F64, F64) X2(f64_eq, F64, F64, B) X2(f64_lt, F64, F64, B) \
    X1(f64_isnan, F64, B) X1(f64_isinf, F64, B) \
    X2(f32_add, F32, F32, F32) X2(f32_sub, F32, F32, F32) X2(f32_mul, F32, F32, F32) X2(f32_div, F32, F32, F32) \
    X1(f32_neg, F32, F32) X1(f32_abs, F32, F32) X1(f32_sqrt, F32, F32) X1(f32_floor, F32, F32) \
    X1(f32_ceil, F32, F32) X1(f32_trunc, F32, F32) X2(f32_eq, F32, F32, B) X2(f32_lt, F32, F32, B) \
    X1(f32_isnan, F32, B) X1(f32_isinf, F32, B) \
    X1(i32_to_i64, I32, I64) X1(u32_to_i64, U32, I64) X1(u32_to_u64, U32, U64) X1(i64_to_i32, I64, I32) \
    X1(u64_to_u32, U64, U32) X1(i32_as_u32, I32, U32) X1(u32_as_i32, U32, I32) X1(i64_as_u64, I64, U64) \
    X1(u64_as_i64, U64, I64) X1(i32_to_f64, I32, F64) X1(i64_to_f64, I64, F64) X1(u64_to_f64, U64, F64) \
    X1(f64_to_i32_trunc, F64, I32) X1(f64_to_i64_trunc, F64, I64) X1(f32_to_f64, F32, F64) X1(f64_to_f32, F64, F32) \
    X1(f64_bits, F64, U64) X1(f64_from_bits, U64, F64) X1(f32_bits, F32, U32) X1(f32_from_bits, U32, F32) \
    X1(char_to_i32, I32, I32) X1(i32_to_char, I32, I32) \
    X1(i8_to_i32, I8, I32) X1(u8_to_i32, U8, I32) X1(i16_to_i32, I16, I32) X1(u16_to_i32, U16, I32) \
    X1(i32_to_i8, I32, I8) X1(i32_to_u8, I32, U8) X1(i32_to_i16, I32, I16) X1(i32_to_u16, I32, U16) \
    X1(f64_high_word, F64, I32) X1(f64_low_word, F64, I32) X2(f64_from_words, I32, I32, F64) \
    X2(big_add, BIG, BIG, BIG) X2(big_sub, BIG, BIG, BIG) X2(big_mul, BIG, BIG, BIG) X1(big_neg, BIG, BIG) \
    X2(big_quot, BIG, BIG, BIG) X2(big_rem, BIG, BIG, BIG) X2(big_eq, BIG, BIG, B) X2(big_lt, BIG, BIG, B) \
    X2(big_and, BIG, BIG, BIG) X2(big_or, BIG, BIG, BIG) X2(big_xor, BIG, BIG, BIG) \
    X2(big_shl, BIG, I32, BIG) X2(big_shr, BIG, I32, BIG) \
    X1(i32_to_big, I32, BIG) X1(i64_to_big, I64, BIG) X1(big_to_i64, BIG, I64)

#define DEF1(n, A, R) static void call_##n(val *a, val *o) { o->F_##R = geng_prim_##n(a[0].F_##A); }
#define DEF2(n, A, B, R) static void call_##n(val *a, val *o) { o->F_##R = geng_prim_##n(a[0].F_##A, a[1].F_##B); }
PRIMS(DEF1, DEF2)

/* §NA22's second group: the row's name, the C function (a D505 name where the
 * primitive is named by its shape; every array in the table holds `Int`s),
 * and the types. */
#define HEAP(Y1, Y2, Y3) \
    Y1(str_length, str_length, S, I32) Y1(str_to_utf8, str_to_utf8, S, S) Y1(str_from_utf8, str_from_utf8, S, S) \
    Y1(str_utf8_valid, str_utf8_valid, S, B) Y2(str_append, str_append, S, S, S) Y2(str_eq, str_eq, S, S, B) \
    Y2(str_cmp, str_cmp, S, S, I32) Y1(str_from_codepoints, str_from_codepoints, A, S) \
    Y2(str_join, str_join, S, A, S) \
    Y1(f64_from_decimal, f64_from_decimal, S, F64) \
    Y1(arr_length, arr_length, A, I32) Y2(arr_get, arr_get_I4, A, I32, I32) Y3(arr_set, arr_set_I4, A, I32, I32, A) \
    Y3(arr_insert, arr_insert_I4, A, I32, I32, A) Y2(arr_remove, arr_remove, A, I32, A) \
    Y3(arr_slice, arr_slice, A, I32, I32, A) Y2(arr_append, arr_append, A, A, A) \
    Y1(bytes_length, bytes_length, S, I32) Y2(bytes_get_u8, bytes_get_u8, S, I32, U8) \
    Y3(bytes_slice, bytes_slice, S, I32, I32, S) Y2(bytes_eq, bytes_eq, S, S, B)

#define HDEF1(n, c, A, R) static void call_##n(val *a, val *o) { o->F_##R = geng_prim_##c(a[0].F_##A); }
#define HDEF2(n, c, A, B, R) static void call_##n(val *a, val *o) { o->F_##R = geng_prim_##c(a[0].F_##A, a[1].F_##B); }
#define HDEF3(n, c, A, B, C, R) \
    static void call_##n(val *a, val *o) { o->F_##R = geng_prim_##c(a[0].F_##A, a[1].F_##B, a[2].F_##C); }
HEAP(HDEF1, HDEF2, HDEF3)

/* The folds take a Geng function, which a table of text cannot carry, so the
 * differential fixes one, as `check.erl` does: `acc * 1000003 + codepoint`,
 * which no reordering of the characters can answer twice. It is a closure of
 * two, as a Geng lambda of two is. */
static int32_t mix_code(void *self, int32_t c, int32_t acc) {
    (void) self;
    return geng_prim_i32_add(geng_prim_i32_mul(acc, 1000003), c);
}
static const geng_info mix_info = {2, NULL};
static geng_closure mix = {(geng_code) mix_code, &mix_info};

static void call_str_foldl(val *a, val *o) { o->i32 = geng_prim_str_foldl_I4(a[0].p, 0, &mix); }
static void call_str_foldr(val *a, val *o) { o->i32 = geng_prim_str_foldr_I4(a[0].p, 0, &mix); }

/* `Array.map`'s shape: `tr_new`, a push per element, `tr_to_array`. */
static void call_tr_build(val *a, val *o) {
    geng_array *in = a[0].p;
    void *t = geng_prim_tr_new(0);
    for (int32_t k = 0; k < in->length; k++) t = geng_prim_tr_push_I4(t, ((int32_t *) GENG_ITEMS(in))[k]);
    o->p = geng_prim_tr_to_array(t);
}

/* `Array.sort`'s: `tr_from_array`, then `tr_set` of `tr_get` from the other
 * end, reading the one transient while writing through the next. */
static void call_tr_reverse(val *a, val *o) {
    geng_array *in = a[0].p;
    int32_t n = in->length;
    void *t = geng_prim_tr_from_array(in);
    void *w = t;
    for (int32_t k = 0; k < n; k++) w = geng_prim_tr_set_I4(w, k, geng_prim_arr_get_I4(in, n - 1 - k));
    o->p = geng_prim_tr_to_array(w);
}

/* D904's and D905's four (m4-puritty.md §VA11), as `check.erl`'s: a
 * transient pushed from empty, so that the primitive writes in place, and the
 * array it answers (D976: nothing reads the older transient). */
static void *pushed(geng_array *in) {
    void *t = geng_prim_tr_new(0);
    for (int32_t k = 0; k < in->length; k++) t = geng_prim_tr_push_I4(t, ((int32_t *) GENG_ITEMS(in))[k]);
    return t;
}
static void *both(void *written, void *older) {
    (void) older;
    return geng_prim_tr_to_array(written);
}
static void call_tr_fill_run(val *a, val *o) {
    void *t = pushed(a[0].p);
    o->p = both(geng_prim_tr_fill_I4(t, a[1].i32, a[2].i32, 99), t);
}
static void call_tr_set_array_run(val *a, val *o) {
    void *t = pushed(a[0].p);
    o->p = both(geng_prim_tr_set_array(t, a[1].i32, a[2].p), t);
}
static void call_tr_copy_within_run(val *a, val *o) {
    void *t = pushed(a[0].p);
    int32_t to = a[1].i32, from = a[2].i32;
    int32_t n = ((geng_array *) a[0].p)->length - (to > from ? to : from);
    o->p = both(geng_prim_tr_copy_within(t, to, from, n), t);
}
static void call_tr_rotate_run(val *a, val *o) {
    void *t = pushed(a[0].p);
    int32_t from = a[1].i32, n = ((geng_array *) a[0].p)->length - from;
    o->p = both(geng_prim_tr_rotate(t, from, n, a[2].i32), t);
}
static void call_tr_slice_run(val *a, val *o) { o->p = geng_prim_tr_slice(pushed(a[0].p), a[1].i32, a[2].i32); }
/* §VA24's `tr_append_slice`: onto a transient pushed from empty, from one
 * made from the array, and the other way about. */
static void call_tr_append_slice_run(val *a, val *o) {
    void *t = pushed(a[0].p);
    o->p = both(geng_prim_tr_append_slice(t, geng_prim_tr_from_array(a[0].p), a[1].i32, a[2].i32), t);
}
static void call_tr_append_slice_frozen(val *a, val *o) {
    void *t = geng_prim_tr_from_array(a[0].p);
    o->p = both(geng_prim_tr_append_slice(t, pushed(a[0].p), a[1].i32, a[2].i32), t);
}
static void call_tr_slice_frozen(val *a, val *o) {
    o->p = geng_prim_tr_slice(geng_prim_tr_from_array(a[0].p), a[1].i32, a[2].i32);
}
static geng_slot thrice_call(void *closure, geng_slot *args) {
    (void) closure;
    return geng_slot_I4(geng_prim_i32_add(geng_prim_i32_mul(geng_get_I4(args[0]), 3), 1));
}
static geng_adapter thrice = {thrice_call};
static void call_tr_generate_run(val *a, val *o) {
    void *t = pushed(a[0].p);
    o->p = both(geng_prim_tr_generate_I4(t, a[1].i32, a[2].i32, NULL, &thrice), t);
}

/* D1018's `bytes_from_array` takes an `Array UInt8`, a byte an item, where
 * the table's arrays hold `Int`s: the row's array is narrowed first. */
static void call_bytes_from_array(val *a, val *o) {
    geng_array *in = a[0].p;
    geng_array *narrow = geng_array_alloc(in->length, 1, 1);
    for (int32_t k = 0; k < in->length; k++) ((uint8_t *) GENG_ITEMS(narrow))[k] = (uint8_t) ((int32_t *) GENG_ITEMS(in))[k];
    o->p = geng_prim_bytes_from_array(narrow);
}

/* D1031's `Bytes.Owned`: each row's owned value made by `bo_from_builder`
 * from a builder the bytes are pushed onto from empty, a byte an item, and
 * read back through `bo_to_bytes`. */
static void *owned_of(geng_bytes *b) {
    void *t = geng_prim_tr_new_I1(0);
    for (int32_t k = 0; k < b->length; k++) t = geng_prim_tr_push_I1(t, (int8_t) b->data[k]);
    return geng_prim_bo_from_builder(t);
}
static void call_bo_length_run(val *a, val *o) { o->i32 = geng_prim_bo_length(owned_of(a[0].p)); }
static void call_bo_get_u8_run(val *a, val *o) { o->i8 = geng_prim_bo_get_u8(owned_of(a[0].p), a[1].i32); }
static void call_bo_take_first_run(val *a, val *o) { o->p = geng_prim_bo_to_bytes(geng_prim_bo_take_first(owned_of(a[0].p), a[1].i32)); }
static void call_bo_append_to_run(val *a, val *o) {
    void *prefix = geng_prim_tr_push_I1(geng_prim_tr_push_I1(geng_prim_tr_new_I1(0), 9), 8);
    void *t = geng_prim_bo_append_to(prefix, owned_of(a[0].p), a[1].i32, a[2].i32);
    o->p = geng_prim_bo_to_bytes(geng_prim_bo_from_builder(t));
}
static void call_bo_from_builder_frozen(val *a, val *o) {
    geng_bytes *b = a[0].p;
    geng_array *items = geng_array_alloc(b->length, 1, 1);
    if (b->length > 0) memcpy(GENG_ITEMS(items), b->data, (size_t) b->length);
    o->p = geng_prim_bo_to_bytes(geng_prim_bo_from_builder(geng_prim_tr_from_array(items)));
}

/* geng-lang review-2026-11-21 §8.4: the rest of the pure primitives
 * (docs/m2-beam.md §BM35), as `check.erl`'s. A builder of bytes is read
 * back widened to `Int`s, since the table's arrays are of `Int`. */
static void *pushed_bytes(geng_array *in) {
    void *t = geng_prim_tr_new_I1(0);
    for (int32_t k = 0; k < in->length; k++) t = geng_prim_tr_push_I1(t, (int8_t) ((int32_t *) GENG_ITEMS(in))[k]);
    return t;
}
static void *pushed_words(geng_array *in) {
    void *t = geng_prim_tr_new_I8(0);
    for (int32_t k = 0; k < in->length; k++) t = geng_prim_tr_push_I8(t, (int64_t) ((int32_t *) GENG_ITEMS(in))[k]);
    return t;
}
static geng_array *widened(geng_array *bytes) {
    geng_array *out = geng_array_alloc(bytes->length, sizeof(int32_t), 1);
    for (int32_t k = 0; k < bytes->length; k++) ((int32_t *) GENG_ITEMS(out))[k] = ((uint8_t *) GENG_ITEMS(bytes))[k];
    return out;
}
static void call_bytes_span_within(val *a, val *o) {
    o->i32 = geng_prim_bytes_span_within(a[0].p, a[1].i32, a[2].i32, a[3].i32, a[4].i32);
}
static void call_tr_span_masked_run(val *a, val *o) {
    o->i32 = geng_prim_tr_span_masked(pushed_words(a[0].p), a[1].i32, a[2].i32, a[3].i32, a[4].i32);
}
static void call_tr_push_utf8_run(val *a, val *o) {
    o->p = widened(geng_prim_tr_to_array(geng_prim_tr_push_utf8(pushed_bytes(a[0].p), a[1].i32)));
}
static void call_tr_append_narrowed_run(val *a, val *o) {
    void *t = geng_prim_tr_append_narrowed(pushed_bytes(a[0].p), pushed_words(a[1].p), a[2].i32, a[3].i32);
    o->p = widened(geng_prim_tr_to_array(t));
}
static void call_tr_length_run(val *a, val *o) { o->i32 = geng_prim_tr_length(pushed(a[0].p)); }
static void call_tr_length_frozen(val *a, val *o) { o->i32 = geng_prim_tr_length(geng_prim_tr_from_array(a[0].p)); }
static void call_tr_get_run(val *a, val *o) { o->i32 = geng_prim_tr_get_I4(pushed(a[0].p), a[1].i32); }
static void call_tr_get_frozen(val *a, val *o) { o->i32 = geng_prim_tr_get_I4(geng_prim_tr_from_array(a[0].p), a[1].i32); }
static void call_tr_build_or_crash(val *a, val *o) {
    geng_array *in = a[0].p;
    void *t = geng_prim_tr_new_or_crash_I4(in->length);
    for (int32_t k = 0; k < in->length; k++) t = geng_prim_tr_push_I4(t, ((int32_t *) GENG_ITEMS(in))[k]);
    o->p = geng_prim_tr_to_array(t);
}
static void call_tr_drop_run(val *a, val *o) { o->i32 = geng_prim_tr_drop_I4(pushed(a[0].p), a[1].i32); }
static void call_bo_drop_run(val *a, val *o) { o->i32 = geng_prim_bo_drop_I4(owned_of(a[0].p), a[1].i32); }
static void call_str_fresh(val *a, val *o) { o->p = geng_prim_str_fresh(a[0].p); }
static void call_str_append_u(val *a, val *o) { o->p = geng_prim_str_append_u(a[0].p, a[1].p); }
static void call_str_append_uu(val *a, val *o) { o->p = geng_prim_str_append_uu(a[0].p, a[1].p); }
static void call_arr_fresh(val *a, val *o) { o->p = geng_prim_arr_fresh(a[0].p); }
static void call_arr_append_u(val *a, val *o) { o->p = geng_prim_arr_append_u(a[0].p, a[1].p); }
static void call_arr_append_uu(val *a, val *o) { o->p = geng_prim_arr_append_uu(a[0].p, a[1].p); }

typedef struct {
    const char *name;
    int arity;
    ty args[8];
    ty result;
    void (*call)(val *, val *);
} entry;

#define ENT1(n, A, R) {#n, 1, {T_##A, T_I32, T_I32}, T_##R, call_##n},
#define ENT2(n, A, B, R) {#n, 2, {T_##A, T_##B, T_I32}, T_##R, call_##n},
#define HENT1(n, c, A, R) {#n, 1, {T_##A, T_I32, T_I32}, T_##R, call_##n},
#define HENT2(n, c, A, B, R) {#n, 2, {T_##A, T_##B, T_I32}, T_##R, call_##n},
#define HENT3(n, c, A, B, C, R) {#n, 3, {T_##A, T_##B, T_##C}, T_##R, call_##n},
static const entry table[] = {
    PRIMS(ENT1, ENT2) HEAP(HENT1, HENT2, HENT3)
    {"str_foldl", 1, {T_S, T_I32, T_I32}, T_I32, call_str_foldl},
    {"str_foldr", 1, {T_S, T_I32, T_I32}, T_I32, call_str_foldr},
    {"tr_build", 1, {T_A, T_I32, T_I32}, T_A, call_tr_build},
    {"tr_reverse", 1, {T_A, T_I32, T_I32}, T_A, call_tr_reverse},
    {"tr_fill_run", 3, {T_A, T_I32, T_I32}, T_A, call_tr_fill_run},
    {"tr_set_array_run", 3, {T_A, T_I32, T_A}, T_A, call_tr_set_array_run},
    {"tr_copy_within_run", 3, {T_A, T_I32, T_I32}, T_A, call_tr_copy_within_run},
    {"tr_generate_run", 3, {T_A, T_I32, T_I32}, T_A, call_tr_generate_run},
    {"tr_rotate_run", 3, {T_A, T_I32, T_I32}, T_A, call_tr_rotate_run},
    {"tr_slice_run", 3, {T_A, T_I32, T_I32}, T_A, call_tr_slice_run},
    {"tr_slice_frozen", 3, {T_A, T_I32, T_I32}, T_A, call_tr_slice_frozen},
    {"tr_append_slice_run", 3, {T_A, T_I32, T_I32}, T_A, call_tr_append_slice_run},
    {"tr_append_slice_frozen", 3, {T_A, T_I32, T_I32}, T_A, call_tr_append_slice_frozen},
    {"bytes_from_array", 1, {T_A, T_I32, T_I32}, T_S, call_bytes_from_array},
    {"bo_length_run", 1, {T_S, T_I32, T_I32}, T_I32, call_bo_length_run},
    {"bo_get_u8_run", 2, {T_S, T_I32, T_I32}, T_U8, call_bo_get_u8_run},
    {"bo_take_first_run", 2, {T_S, T_I32, T_I32}, T_S, call_bo_take_first_run},
    {"bo_append_to_run", 3, {T_S, T_I32, T_I32}, T_S, call_bo_append_to_run},
    {"bo_from_builder_frozen", 1, {T_S, T_I32, T_I32}, T_S, call_bo_from_builder_frozen},
    {"bytes_span_within", 5, {T_S, T_I32, T_I32, T_I32, T_I32}, T_I32, call_bytes_span_within},
    {"tr_span_masked_run", 5, {T_A, T_I32, T_I32, T_I32, T_I32}, T_I32, call_tr_span_masked_run},
    {"tr_push_utf8_run", 2, {T_A, T_I32}, T_A, call_tr_push_utf8_run},
    {"tr_append_narrowed_run", 4, {T_A, T_A, T_I32, T_I32}, T_A, call_tr_append_narrowed_run},
    {"tr_length_run", 1, {T_A}, T_I32, call_tr_length_run},
    {"tr_length_frozen", 1, {T_A}, T_I32, call_tr_length_frozen},
    {"tr_get_run", 2, {T_A, T_I32}, T_I32, call_tr_get_run},
    {"tr_get_frozen", 2, {T_A, T_I32}, T_I32, call_tr_get_frozen},
    {"tr_build_or_crash", 1, {T_A}, T_A, call_tr_build_or_crash},
    {"tr_drop_run", 2, {T_A, T_I32}, T_I32, call_tr_drop_run},
    {"bo_drop_run", 2, {T_S, T_I32}, T_I32, call_bo_drop_run},
    {"str_fresh", 1, {T_S}, T_S, call_str_fresh},
    {"str_append_u", 2, {T_S, T_S}, T_S, call_str_append_u},
    {"str_append_uu", 2, {T_S, T_S}, T_S, call_str_append_uu},
    {"arr_fresh", 1, {T_A}, T_A, call_arr_fresh},
    {"arr_append_u", 2, {T_A, T_A}, T_A, call_arr_append_u},
    {"arr_append_uu", 2, {T_A, T_A}, T_A, call_arr_append_uu},
};
#define TABLE_SIZE (sizeof table / sizeof table[0])

/* The README's tags: `i` a decimal integer, `b1`/`b0` a Bool, `f` a double's
 * sixteen hex digits. A float is compared as bits, with NaN the one quiet
 * pattern, as gen.js writes it. */

/* A `BigInt` in decimal (geng-lang Dgmk30): divided down by 10^9 a word at a
 * time, on a copy of its limbs. */
static void big_decimal(const geng_big *x, char *out, size_t size) {
    if (x->length == 0) {
        snprintf(out, size, "i0");
        return;
    }
    uint32_t *limbs = malloc((size_t) x->length * 4);
    memcpy(limbs, x->limbs, (size_t) x->length * 4);
    int32_t n = x->length;
    char digits[1 << 12];
    size_t at = sizeof digits - 1;
    digits[at] = 0;
    while (n > 0) {
        uint64_t rem = 0;
        for (int32_t k = n - 1; k >= 0; k--) {
            uint64_t cur = (rem << 32) | limbs[k];
            limbs[k] = (uint32_t) (cur / 1000000000u);
            rem = cur % 1000000000u;
        }
        while (n > 0 && limbs[n - 1] == 0) n--;
        for (int d = 0; d < 9 && (n > 0 || rem > 0); d++) {
            digits[--at] = (char) ('0' + rem % 10);
            rem /= 10;
        }
    }
    free(limbs);
    snprintf(out, size, "i%s%s", x->negative ? "-" : "", digits + at);
}

static int decode(const char *text, ty t, val *out) {
    if (text[0] == 'i' && t == T_BIG) {
        out->p = geng_big_from_decimal(text + 1);
        return 1;
    }
    if (text[0] == 'i') {
        if (t == T_U64) {
            out->i64 = (int64_t) strtoull(text + 1, NULL, 10);
        } else {
            long long n = strtoll(text + 1, NULL, 10);
            switch (t) {
            case T_I64: out->i64 = (int64_t) n; break;
            case T_I8: case T_U8: out->i8 = (int8_t) (uint8_t) n; break;
            case T_I16: case T_U16: out->i16 = (int16_t) (uint16_t) n; break;
            default: out->i32 = (int32_t) (uint32_t) n; break;
            }
        }
        return 1;
    }
    if (text[0] == 'b') {
        out->i32 = text[1] == '1' ? GENG_TRUE : GENG_FALSE;
        return 1;
    }
    if (text[0] == 's') {
        size_t n = strlen(text + 1) / 2;
        geng_bytes *b = geng_bytes_new((int32_t) n);
        for (size_t k = 0; k < n; k++) {
            char pair[3] = {text[1 + 2 * k], text[2 + 2 * k], 0};
            b->data[k] = (uint8_t) strtoul(pair, NULL, 16);
        }
        out->p = b;
        return 1;
    }
    if (text[0] == 'A' && text[1] == 's') {
        /* An array of strings, for `str_join` (D1052): `As..;s..`, each
         * element decoded as a string. Hex has no `;`. */
        int32_t n = 1;
        for (const char *c = text + 1; *c; c++) n += *c == ';';
        geng_array *a = geng_array_alloc(n, sizeof(void *), 0);
        const char *c = text + 1;
        for (int32_t k = 0; k < n; k++) {
            const char *end = strchr(c, ';');
            size_t len = end ? (size_t) (end - c) : strlen(c);
            char *piece = malloc(len + 1);
            memcpy(piece, c, len);
            piece[len] = 0;
            val v;
            decode(piece, T_S, &v);
            free(piece);
            ((void **) GENG_ITEMS(a))[k] = v.p;
            c += len + 1;
        }
        out->p = a;
        return 1;
    }
    if (text[0] == 'A') {
        int32_t n = 0;
        for (const char *c = text + 1; *c; c++) n += *c == 'i';
        geng_array *a = geng_array_alloc(n, sizeof(int32_t), 1);
        const char *c = text + 1;
        for (int32_t k = 0; k < n; k++) {
            c = strchr(c, 'i');
            ((int32_t *) GENG_ITEMS(a))[k] = (int32_t) strtol(c + 1, (char **) &c, 10);
        }
        out->p = a;
        return 1;
    }
    if (text[0] == 'f') {
        uint64_t bits = strtoull(text + 1, NULL, 16);
        double d;
        memcpy(&d, &bits, sizeof d);
        if (t == T_F32) out->f32 = (float) d; else out->f64 = d;
        return 1;
    }
    return 0;
}

static void encode(val v, ty t, char *out, size_t size) {
    switch (t) {
    case T_I32: snprintf(out, size, "i%" PRId32, v.i32); break;
    case T_U32: snprintf(out, size, "i%" PRIu32, (uint32_t) v.i32); break;
    case T_I64: snprintf(out, size, "i%" PRId64, v.i64); break;
    case T_U64: snprintf(out, size, "i%" PRIu64, (uint64_t) v.i64); break;
    case T_BIG: big_decimal(v.p, out, size); break;
    case T_I8: snprintf(out, size, "i%d", (int) v.i8); break;
    case T_U8: snprintf(out, size, "i%u", (unsigned) (uint8_t) v.i8); break;
    case T_I16: snprintf(out, size, "i%d", (int) v.i16); break;
    case T_U16: snprintf(out, size, "i%u", (unsigned) (uint16_t) v.i16); break;
    case T_B: snprintf(out, size, "%s", v.i32 == GENG_TRUE ? "b1" : v.i32 == GENG_FALSE ? "b0" : "b?"); break;
    case T_S: {
        geng_bytes *b = v.p;
        size_t at = (size_t) snprintf(out, size, "s");
        for (int32_t k = 0; k < b->length && at + 3 < size; k++) at += (size_t) snprintf(out + at, size - at, "%02x", b->data[k]);
        break;
    }
    case T_A: {
        geng_array *a = v.p;
        size_t at = (size_t) snprintf(out, size, "A");
        for (int32_t k = 0; k < a->length && at + 16 < size; k++) {
            at += (size_t) snprintf(out + at, size - at, "%si%" PRId32, k ? ";" : "", ((int32_t *) GENG_ITEMS(a))[k]);
        }
        break;
    }
    case T_F64:
    case T_F32: {
        double d = t == T_F32 ? (double) v.f32 : v.f64;
        uint64_t bits;
        memcpy(&bits, &d, sizeof bits);
        if (isnan(d)) bits = UINT64_C(0x7FF8000000000000);
        snprintf(out, size, "f%016" PRIx64, bits);
        break;
    }
    }
}

/* `Bytes.Encode.encode`'s shape: `bt_new(size)`, a run of `bt_set_bytes`
 * at `{offset, bytes}` pairs, `bt_to_bytes`. The row is text, since a write is
 * a pair: `i<size>|A<i<at>;s<hex>>|…`. */
static int bt_build(const char *args, const char *want, int mode) {
    char copy[1 << 12];
    snprintf(copy, sizeof copy, "%s", args);
    char *part = strtok(copy, "|");
    val size;
    decode(part, T_I32, &size);
    void *t = geng_prim_bt_new(size.i32);
    while ((part = strtok(NULL, "|")) != NULL) {
        char *semi = strchr(part, ';');
        *semi = 0;
        val at, chunk;
        decode(part + 1, T_I32, &at);
        if (mode == 1) {
            decode(semi + 1, T_I32, &chunk);
            t = geng_prim_bt_set_u8(t, at.i32, chunk.i32);
        } else {
            decode(semi + 1, T_S, &chunk);
            t = geng_prim_bt_set_bytes(t, at.i32, chunk.p);
        }
    }
    char text[1 << 12];
    if (mode == 2) {
        val got = {.i32 = geng_prim_bt_length(t)};
        encode(got, T_I32, text, sizeof text);
    } else {
        val got = {.p = geng_prim_bt_to_bytes(t)};
        encode(got, T_S, text, sizeof text);
    }
    return strcmp(text, want) == 0;
}

static const entry *find(const char *name) {
    for (size_t k = 0; k < TABLE_SIZE; k++) {
        if (strcmp(table[k].name, name) == 0) return &table[k];
    }
    return NULL;
}

#define SHOWN 20
#define MAX_MISSING 256

int main(int argc, char **argv) {
    if (argc != 2) {
        fprintf(stderr, "usage: check TABLE\n");
        return 2;
    }
    FILE *in = fopen(argv[1], "r");
    if (in == NULL) {
        perror(argv[1]);
        return 2;
    }
    static char line[1 << 16];
    long rows = 0, checked = 0, bad = 0;
    int bt_seen = 0;
    int seen[TABLE_SIZE] = {0};
    static char missing[MAX_MISSING][64];
    int nmissing = 0;
    while (fgets(line, sizeof line, in) != NULL) {
        line[strcspn(line, "\n")] = 0;
        if (line[0] == 0) continue;
        rows++;
        char *name = line;
        char *args = strchr(name, '\t');
        if (args == NULL) continue;
        *args++ = 0;
        char *want = strchr(args, '\t');
        if (want == NULL) continue;
        *want++ = 0;
        /* `bt_build`, the same a byte at a time through `bt_set_u8`, and
         * `bt_length` after the same writes. */
        int bt_mode = strcmp(name, "bt_build") == 0 ? 0 : strcmp(name, "bt_build_u8") == 0 ? 1 : strcmp(name, "bt_length_run") == 0 ? 2 : -1;
        if (bt_mode >= 0) {
            checked++;
            if (!bt_build(args, want, bt_mode)) {
                if (bad < SHOWN) printf("  %s(%s): the JavaScript answers %s\n", name, args, want);
                bad++;
            }
            bt_seen |= 1 << bt_mode;
            continue;
        }
        const entry *e = find(name);
        if (e == NULL) {
            int known = 0;
            for (int m = 0; m < nmissing; m++) known |= strcmp(missing[m], name) == 0;
            if (!known && nmissing < MAX_MISSING) snprintf(missing[nmissing++], sizeof missing[0], "%.63s", name);
            continue;
        }
        seen[e - table] = 1;
        val in_args[8];
        char copy[1 << 12];
        snprintf(copy, sizeof copy, "%s", args);
        char *part = strtok(copy, "|");
        int k = 0;
        while (part != NULL && k < e->arity) {
            decode(part, e->args[k], &in_args[k]);
            k++;
            part = strtok(NULL, "|");
        }
        val got;
        e->call(in_args, &got);
        char text[1 << 12];
        encode(got, e->result, text, sizeof text);
        checked++;
        if (strcmp(text, want) != 0) {
            if (bad < SHOWN) printf("  %s(%s): the JavaScript answers %s, geng_prim %s\n", name, args, want, text);
            bad++;
        }
    }
    int covered = (bt_seen & 1) + ((bt_seen >> 1) & 1) + ((bt_seen >> 2) & 1);
    for (size_t k = 0; k < TABLE_SIZE; k++) covered += seen[k];
    printf("%ld rows over %d primitives: %ld disagreed\n", checked, covered, bad);
    if (covered != (int) TABLE_SIZE + 3) {
        printf("  %d primitives in the kernel have no rows\n", (int) TABLE_SIZE + 3 - covered);
        bad++;
    }
    printf("%ld rows of %d primitives not in the kernel yet:", rows - checked, nmissing);
    for (int m = 0; m < nmissing; m++) printf(" %s", missing[m]);
    printf("\n");
    return bad ? 1 : 0;
}
