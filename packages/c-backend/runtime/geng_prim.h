/* The primitives (C13), `static inline` (D490). docs/m3-native.md §NA21, §NA22.
 *
 * §NA16's fifth step writes the table group by group, as §BM19.5–§BM19.10
 * wrote the BEAM's. A primitive's C signature is the shapes of its Geng types
 * (D501): `UInt32` is stored in an `int32_t`, `UInt64` in an `int64_t`, the
 * narrow widths in their own, `Bool` is its tag. So each unsigned operation
 * converts to the unsigned type, and back, which C defines for every value.
 *
 * Three rules from D490 run through all of it:
 *
 *   - Wrapping arithmetic is done in the unsigned type, never on a signed
 *     value that can overflow, so it is correct without `-fwrapv`.
 *   - Division and remainder carry A3's guards though the frontend keeps a
 *     zero divisor out: zero answers 0 and the dividend, and MIN / -1 wraps
 *     to MIN with a remainder of 0. A shift takes its count modulo the width,
 *     as JavaScript's does, since C's is undefined past it.
 *   - A comparison answers `Bool`'s tag, GENG_TRUE or GENG_FALSE, which the
 *     program defines from `core`'s declaration before it includes this.
 *
 * `harness/c-prim-diff` holds every primitive here to the JavaScript the JS
 * backend emits for it, at every combination of a list of edge values.
 */

#ifndef GENG_PRIM_H
#define GENG_PRIM_H

#include <math.h>
#include <stdlib.h>
#include <string.h>

#include "geng.h"

#define GENG_BOOL(x) ((x) ? GENG_TRUE : GENG_FALSE)

/* ---- IntOp: Int ------------------------------------------------------------ */

static inline int32_t geng_prim_i32_add(int32_t a, int32_t b) { return (int32_t) ((uint32_t) a + (uint32_t) b); }
static inline int32_t geng_prim_i32_sub(int32_t a, int32_t b) { return (int32_t) ((uint32_t) a - (uint32_t) b); }
static inline int32_t geng_prim_i32_mul(int32_t a, int32_t b) { return (int32_t) ((uint32_t) a * (uint32_t) b); }
static inline int32_t geng_prim_i32_neg(int32_t a) { return (int32_t) (0u - (uint32_t) a); }

static inline int32_t geng_prim_i32_div(int32_t a, int32_t b) {
    if (b == 0) return 0;
    if (b == -1) return geng_prim_i32_neg(a);
    return a / b;
}

static inline int32_t geng_prim_i32_rem(int32_t a, int32_t b) {
    if (b == 0) return a;
    if (b == -1) return 0;
    return a % b;
}

static inline int32_t geng_prim_i32_eq(int32_t a, int32_t b) { return GENG_BOOL(a == b); }
static inline int32_t geng_prim_i32_lt(int32_t a, int32_t b) { return GENG_BOOL(a < b); }
static inline int32_t geng_prim_i32_and(int32_t a, int32_t b) { return a & b; }
static inline int32_t geng_prim_i32_or(int32_t a, int32_t b) { return a | b; }
static inline int32_t geng_prim_i32_xor(int32_t a, int32_t b) { return a ^ b; }
static inline int32_t geng_prim_i32_not(int32_t a) { return ~a; }
static inline int32_t geng_prim_i32_shl(int32_t a, int32_t s) { return (int32_t) ((uint32_t) a << ((uint32_t) s & 31)); }

/* Arithmetic, and written so: C leaves `>>` of a negative value to the
 * implementation. */
static inline int32_t geng_prim_i32_shr(int32_t a, int32_t s) {
    uint32_t n = (uint32_t) s & 31;
    return a < 0 ? ~(int32_t) (~(uint32_t) a >> n) : (int32_t) ((uint32_t) a >> n);
}

static inline int32_t geng_prim_i32_ushr(int32_t a, int32_t s) { return (int32_t) ((uint32_t) a >> ((uint32_t) s & 31)); }
static inline int32_t geng_prim_i32_clz(int32_t a) { return a == 0 ? 32 : __builtin_clz((uint32_t) a); }

/* ---- IntOp: Int64 ---------------------------------------------------------- */

static inline int64_t geng_prim_i64_add(int64_t a, int64_t b) { return (int64_t) ((uint64_t) a + (uint64_t) b); }
static inline int64_t geng_prim_i64_sub(int64_t a, int64_t b) { return (int64_t) ((uint64_t) a - (uint64_t) b); }
static inline int64_t geng_prim_i64_mul(int64_t a, int64_t b) { return (int64_t) ((uint64_t) a * (uint64_t) b); }
static inline int64_t geng_prim_i64_neg(int64_t a) { return (int64_t) (0u - (uint64_t) a); }

static inline int64_t geng_prim_i64_div(int64_t a, int64_t b) {
    if (b == 0) return 0;
    if (b == -1) return geng_prim_i64_neg(a);
    return a / b;
}

static inline int64_t geng_prim_i64_rem(int64_t a, int64_t b) {
    if (b == 0) return a;
    if (b == -1) return 0;
    return a % b;
}

static inline int32_t geng_prim_i64_eq(int64_t a, int64_t b) { return GENG_BOOL(a == b); }
static inline int32_t geng_prim_i64_lt(int64_t a, int64_t b) { return GENG_BOOL(a < b); }
static inline int64_t geng_prim_i64_and(int64_t a, int64_t b) { return a & b; }
static inline int64_t geng_prim_i64_or(int64_t a, int64_t b) { return a | b; }
static inline int64_t geng_prim_i64_xor(int64_t a, int64_t b) { return a ^ b; }
static inline int64_t geng_prim_i64_not(int64_t a) { return ~a; }
static inline int64_t geng_prim_i64_shl(int64_t a, int32_t s) { return (int64_t) ((uint64_t) a << ((uint32_t) s & 63)); }

static inline int64_t geng_prim_i64_shr(int64_t a, int32_t s) {
    uint32_t n = (uint32_t) s & 63;
    return a < 0 ? ~(int64_t) (~(uint64_t) a >> n) : (int64_t) ((uint64_t) a >> n);
}

static inline int64_t geng_prim_i64_ushr(int64_t a, int32_t s) { return (int64_t) ((uint64_t) a >> ((uint32_t) s & 63)); }

/* ---- IntOp: UInt32, stored in an int32_t ----------------------------------- */

static inline int32_t geng_prim_u32_add(int32_t a, int32_t b) { return (int32_t) ((uint32_t) a + (uint32_t) b); }
static inline int32_t geng_prim_u32_sub(int32_t a, int32_t b) { return (int32_t) ((uint32_t) a - (uint32_t) b); }
static inline int32_t geng_prim_u32_mul(int32_t a, int32_t b) { return (int32_t) ((uint32_t) a * (uint32_t) b); }
static inline int32_t geng_prim_u32_neg(int32_t a) { return (int32_t) (0u - (uint32_t) a); }
static inline int32_t geng_prim_u32_div(int32_t a, int32_t b) { return b == 0 ? 0 : (int32_t) ((uint32_t) a / (uint32_t) b); }
static inline int32_t geng_prim_u32_rem(int32_t a, int32_t b) { return b == 0 ? a : (int32_t) ((uint32_t) a % (uint32_t) b); }
static inline int32_t geng_prim_u32_eq(int32_t a, int32_t b) { return GENG_BOOL(a == b); }
static inline int32_t geng_prim_u32_lt(int32_t a, int32_t b) { return GENG_BOOL((uint32_t) a < (uint32_t) b); }
static inline int32_t geng_prim_u32_and(int32_t a, int32_t b) { return a & b; }
static inline int32_t geng_prim_u32_or(int32_t a, int32_t b) { return a | b; }
static inline int32_t geng_prim_u32_xor(int32_t a, int32_t b) { return a ^ b; }
static inline int32_t geng_prim_u32_not(int32_t a) { return ~a; }
static inline int32_t geng_prim_u32_shl(int32_t a, int32_t s) { return (int32_t) ((uint32_t) a << ((uint32_t) s & 31)); }
static inline int32_t geng_prim_u32_ushr(int32_t a, int32_t s) { return (int32_t) ((uint32_t) a >> ((uint32_t) s & 31)); }

/* ---- IntOp: UInt64, stored in an int64_t ----------------------------------- */

static inline int64_t geng_prim_u64_add(int64_t a, int64_t b) { return (int64_t) ((uint64_t) a + (uint64_t) b); }
static inline int64_t geng_prim_u64_sub(int64_t a, int64_t b) { return (int64_t) ((uint64_t) a - (uint64_t) b); }
static inline int64_t geng_prim_u64_mul(int64_t a, int64_t b) { return (int64_t) ((uint64_t) a * (uint64_t) b); }
static inline int64_t geng_prim_u64_neg(int64_t a) { return (int64_t) (0u - (uint64_t) a); }
static inline int64_t geng_prim_u64_div(int64_t a, int64_t b) { return b == 0 ? 0 : (int64_t) ((uint64_t) a / (uint64_t) b); }
static inline int64_t geng_prim_u64_rem(int64_t a, int64_t b) { return b == 0 ? a : (int64_t) ((uint64_t) a % (uint64_t) b); }
static inline int32_t geng_prim_u64_eq(int64_t a, int64_t b) { return GENG_BOOL(a == b); }
static inline int32_t geng_prim_u64_lt(int64_t a, int64_t b) { return GENG_BOOL((uint64_t) a < (uint64_t) b); }
static inline int64_t geng_prim_u64_and(int64_t a, int64_t b) { return a & b; }
static inline int64_t geng_prim_u64_or(int64_t a, int64_t b) { return a | b; }
static inline int64_t geng_prim_u64_xor(int64_t a, int64_t b) { return a ^ b; }
static inline int64_t geng_prim_u64_not(int64_t a) { return ~a; }
static inline int64_t geng_prim_u64_shl(int64_t a, int32_t s) { return (int64_t) ((uint64_t) a << ((uint32_t) s & 63)); }
static inline int64_t geng_prim_u64_ushr(int64_t a, int32_t s) { return (int64_t) ((uint64_t) a >> ((uint32_t) s & 63)); }

/* ---- FloatOp --------------------------------------------------------------- *
 *
 * IEEE's own, with the build's -ffp-contract=off and SSE (D490). A float
 * operation is done in float: on SSE that is one rounding, the same answer
 * JavaScript's `Math.fround` of the double operation gives, since a double
 * holds more than twice a float's precision. */

static inline double geng_prim_f64_add(double a, double b) { return a + b; }
static inline double geng_prim_f64_sub(double a, double b) { return a - b; }
static inline double geng_prim_f64_mul(double a, double b) { return a * b; }
static inline double geng_prim_f64_div(double a, double b) { return a / b; }
static inline double geng_prim_f64_neg(double a) { return -a; }
static inline double geng_prim_f64_abs(double a) { return fabs(a); }
static inline double geng_prim_f64_sqrt(double a) { return sqrt(a); }
static inline double geng_prim_f64_floor(double a) { return floor(a); }
static inline double geng_prim_f64_ceil(double a) { return ceil(a); }
static inline double geng_prim_f64_trunc(double a) { return trunc(a); }
static inline int32_t geng_prim_f64_eq(double a, double b) { return GENG_BOOL(a == b); }
static inline int32_t geng_prim_f64_lt(double a, double b) { return GENG_BOOL(a < b); }
static inline int32_t geng_prim_f64_isnan(double a) { return GENG_BOOL(isnan(a)); }
static inline int32_t geng_prim_f64_isinf(double a) { return GENG_BOOL(isinf(a)); }

static inline float geng_prim_f32_add(float a, float b) { return a + b; }
static inline float geng_prim_f32_sub(float a, float b) { return a - b; }
static inline float geng_prim_f32_mul(float a, float b) { return a * b; }
static inline float geng_prim_f32_div(float a, float b) { return a / b; }
static inline float geng_prim_f32_neg(float a) { return -a; }
static inline float geng_prim_f32_abs(float a) { return fabsf(a); }
static inline float geng_prim_f32_sqrt(float a) { return sqrtf(a); }
static inline float geng_prim_f32_floor(float a) { return floorf(a); }
static inline float geng_prim_f32_ceil(float a) { return ceilf(a); }
static inline float geng_prim_f32_trunc(float a) { return truncf(a); }
static inline int32_t geng_prim_f32_eq(float a, float b) { return GENG_BOOL(a == b); }
static inline int32_t geng_prim_f32_lt(float a, float b) { return GENG_BOOL(a < b); }
static inline int32_t geng_prim_f32_isnan(float a) { return GENG_BOOL(isnan(a)); }
static inline int32_t geng_prim_f32_isinf(float a) { return GENG_BOOL(isinf(a)); }

/* ---- ConvOp ---------------------------------------------------------------- *
 *
 * A same-width reinterpretation is the identity: `UInt32` and `Int` are both
 * an int32_t (D501). A narrowing keeps the low bits, through the unsigned
 * type. A truncation's precondition is "finite and in range" (A10 saturates
 * in Geng first), so the cast is defined wherever it is reached. */

static inline int64_t geng_prim_i32_to_i64(int32_t a) { return a; }
static inline int64_t geng_prim_u32_to_i64(int32_t a) { return (int64_t) (uint32_t) a; }
static inline int64_t geng_prim_u32_to_u64(int32_t a) { return (int64_t) (uint32_t) a; }
static inline int32_t geng_prim_i64_to_i32(int64_t a) { return (int32_t) (uint32_t) (uint64_t) a; }
static inline int32_t geng_prim_u64_to_u32(int64_t a) { return (int32_t) (uint32_t) (uint64_t) a; }
static inline int32_t geng_prim_i32_as_u32(int32_t a) { return a; }
static inline int32_t geng_prim_u32_as_i32(int32_t a) { return a; }
static inline int64_t geng_prim_i64_as_u64(int64_t a) { return a; }
static inline int64_t geng_prim_u64_as_i64(int64_t a) { return a; }
static inline double geng_prim_i32_to_f64(int32_t a) { return (double) a; }
static inline double geng_prim_i64_to_f64(int64_t a) { return (double) a; }
static inline double geng_prim_u64_to_f64(int64_t a) { return (double) (uint64_t) a; }
static inline int32_t geng_prim_f64_to_i32_trunc(double a) { return (int32_t) a; }
static inline int64_t geng_prim_f64_to_i64_trunc(double a) { return (int64_t) a; }
static inline double geng_prim_f32_to_f64(float a) { return (double) a; }
static inline float geng_prim_f64_to_f32(double a) { return (float) a; }
static inline int32_t geng_prim_char_to_i32(int32_t a) { return a; }
static inline int32_t geng_prim_i32_to_char(int32_t a) { return a; }

static inline int32_t geng_prim_i8_to_i32(int8_t a) { return a; }
static inline int32_t geng_prim_u8_to_i32(int8_t a) { return (int32_t) (uint8_t) a; }
static inline int32_t geng_prim_i16_to_i32(int16_t a) { return a; }
static inline int32_t geng_prim_u16_to_i32(int16_t a) { return (int32_t) (uint16_t) a; }
static inline int8_t geng_prim_i32_to_i8(int32_t a) { return (int8_t) (uint8_t) (uint32_t) a; }
static inline int8_t geng_prim_i32_to_u8(int32_t a) { return (int8_t) (uint8_t) (uint32_t) a; }
static inline int16_t geng_prim_i32_to_i16(int32_t a) { return (int16_t) (uint16_t) (uint32_t) a; }
static inline int16_t geng_prim_i32_to_u16(int32_t a) { return (int16_t) (uint16_t) (uint32_t) a; }

/* A9's bits, moved as bits: a NaN keeps its sign and payload, as JavaScript's
 * typed arrays keep them (D235), so a NaN read from bytes writes back the same
 * bytes (`accept/bytes-widths`). The BEAM's `nan` cannot, which is its
 * registered divergence (A1), not this backend's (§NA24). */

static inline int64_t geng_prim_f64_bits(double a) {
    uint64_t bits;
    memcpy(&bits, &a, sizeof bits);
    return (int64_t) bits;
}

static inline double geng_prim_f64_from_bits(int64_t a) {
    double d;
    memcpy(&d, &a, sizeof d);
    return d;
}

static inline int32_t geng_prim_f32_bits(float a) {
    uint32_t bits;
    memcpy(&bits, &a, sizeof bits);
    return (int32_t) bits;
}

static inline float geng_prim_f32_from_bits(int32_t a) {
    float f;
    memcpy(&f, &a, sizeof f);
    return f;
}

/* D391's words, for the fdlibm port. */

static inline int32_t geng_prim_f64_high_word(double a) {
    return (int32_t) (uint32_t) ((uint64_t) geng_prim_f64_bits(a) >> 32);
}

static inline int32_t geng_prim_f64_low_word(double a) {
    return (int32_t) (uint32_t) (uint64_t) geng_prim_f64_bits(a);
}

static inline double geng_prim_f64_from_words(int32_t high, int32_t low) {
    return geng_prim_f64_from_bits((int64_t) (((uint64_t) (uint32_t) high << 32) | (uint32_t) low));
}

/* ---- StrOp (D8, D206, §NA22) -------------------------------------------------
 *
 * A `String` is UTF-8 bytes (geng.h), and D206's offsets are opaque: a byte
 * offset here, as on the BEAM, where JavaScript's is a code unit (§Z3). Every
 * offset a primitive is given came from another in this group or from
 * `str_end`, so it is on a character boundary, which is the precondition the
 * decoding ones are written to. What UTF-8 buys is the BEAM's list (§BM19.8):
 * `str_to_utf8` and `str_from_utf8` are the identity, `str_cmp` is `memcmp`,
 * and `str_find` needs no boundary check, a needle's first byte being a lead
 * byte. */

/* Atomic: its one pointer is `data`, into itself, so Boehm neither clears nor
 * scans one too large for the nursery (m3-closeout.md §CL18). */
static inline geng_bytes *geng_bytes_new(int32_t length) {
    geng_bytes *it = geng_alloc_atomic(sizeof *it + (size_t) length, GENG_HEADER_BYTES(sizeof *it + (size_t) length));
    it->length = length;
    it->pad = 0;
    it->data = (uint8_t *) (it + 1);
    it->buffer = NULL;
    it->block = NULL;
    return it;
}

/* A string's `pad` is its count of characters plus one once something has
 * counted them, and 0 until then (D778, m3-closeout.md §CL18): `str_length`
 * counts once, and a slice of a string whose every character is one byte
 * knows its own count, so that `String.slice`'s test of whether an index is
 * an offset costs O(1) on ASCII text, as V8's one-byte strings make it on
 * node. Written relaxed, since a literal is shared by every thread of a
 * library (m3-embed.md). Bytes never read it. */
static inline int32_t geng_str_counted(geng_bytes *x) {
    return (int32_t) ((uint32_t) __atomic_load_n(&x->pad, __ATOMIC_RELAXED) - 1u);
}

static inline void geng_str_set_count(geng_bytes *x, int32_t count) {
    __atomic_store_n(&x->pad, (int32_t) ((uint32_t) count + 1u), __ATOMIC_RELAXED);
}

static inline geng_bytes *geng_bytes_view(geng_bytes *of, int32_t from, int32_t to) {
    geng_bytes *it = geng_alloc(sizeof *it, GENG_HEADER_BYTES(sizeof *it));
    it->length = to - from;
    it->pad = geng_str_counted(of) == of->length ? (int32_t) ((uint32_t) (to - from) + 1u) : 0;
    it->data = of->data + from;
    it->buffer = NULL;
    /* The start of the block, whichever holds the bytes (geng.h); a
     * literal's are in none. */
    it->block = of->block                          ? of->block
                : of->buffer                       ? (void *) of->buffer
                : of->data == (uint8_t *) (of + 1) ? (void *) of
                                                   : NULL;
    return it;
}

/* Counting characters is counting the bytes that are not continuations. */
static inline int32_t geng_utf8_count(const uint8_t *p, int32_t n) {
    int32_t count = 0;
    for (int32_t k = 0; k < n; k++) count += (p[k] & 0xC0) != 0x80;
    return count;
}

/* The character that starts at `k`, and the offset after it. */
static inline int32_t geng_utf8_decode(const uint8_t *p, int32_t *k) {
    uint32_t c = p[*k];
    if (c < 0x80) { *k += 1; return (int32_t) c; }
    if (c < 0xE0) { c = ((c & 0x1F) << 6) | (p[*k + 1] & 0x3F); *k += 2; return (int32_t) c; }
    if (c < 0xF0) { c = ((c & 0x0F) << 12) | ((p[*k + 1] & 0x3Fu) << 6) | (p[*k + 2] & 0x3F); *k += 3; return (int32_t) c; }
    c = ((c & 0x07) << 18) | ((p[*k + 1] & 0x3Fu) << 12) | ((p[*k + 2] & 0x3Fu) << 6) | (p[*k + 3] & 0x3F);
    *k += 4;
    return (int32_t) c;
}

static inline int32_t geng_utf8_encode(uint32_t c, uint8_t *out) {
    if (c < 0x80) { out[0] = (uint8_t) c; return 1; }
    if (c < 0x800) { out[0] = (uint8_t) (0xC0 | (c >> 6)); out[1] = (uint8_t) (0x80 | (c & 0x3F)); return 2; }
    if (c < 0x10000) {
        out[0] = (uint8_t) (0xE0 | (c >> 12));
        out[1] = (uint8_t) (0x80 | ((c >> 6) & 0x3F));
        out[2] = (uint8_t) (0x80 | (c & 0x3F));
        return 3;
    }
    out[0] = (uint8_t) (0xF0 | (c >> 18));
    out[1] = (uint8_t) (0x80 | ((c >> 12) & 0x3F));
    out[2] = (uint8_t) (0x80 | ((c >> 6) & 0x3F));
    out[3] = (uint8_t) (0x80 | (c & 0x3F));
    return 4;
}

static inline int32_t geng_prim_str_length(void *s) {
    geng_bytes *x = s;
    int32_t known = geng_str_counted(x);
    if (known >= 0) return known;
    int32_t count = geng_utf8_count(x->data, x->length);
    geng_str_set_count(x, count);
    return count;
}

/* An append writes in place when the left string ends where its buffer's
 * written bytes end and there is room, or when the right string starts where
 * its buffer's written bytes start and there is room before them: every string
 * already made views only written bytes, so none of them changes. Otherwise it
 * copies into a buffer with room for as much again, so a run of appends is
 * amortized O(1), which `Json.Encode` building a 100,000-level document needs
 * (`accept/json-deep`, §NA24). The room is on both sides, three quarters of it
 * on the side of the shorter operand, which is the side a fold is adding to
 * (D607, m3-sweep.md §SW16): `piece ++ acc` and `String.pushFirst` as well
 * as `acc ++ piece`. Each side keeps a quarter, so a string grown at both
 * ends, `"(" ++ s ++ ")"`, is amortized O(1) as well. */
static inline void *geng_prim_str_append(void *a, void *b) {
    geng_bytes *x = a;
    geng_bytes *y = b;
    if (x->length == 0) return b;
    if (y->length == 0) return a;
    if ((int64_t) x->length + y->length > INT32_MAX) geng_crash("String.append: the result is longer than 2^31 - 1 bytes");
    int32_t n = x->length + y->length;
    geng_buffer *buf = x->buffer;
    geng_buffer *ybuf = y->buffer;
    uint8_t *data;
    if (buf && x->data + x->length == (uint8_t *) (buf + 1) + buf->used && (int64_t) buf->used + y->length <= buf->capacity) {
        memcpy((uint8_t *) (buf + 1) + buf->used, y->data, (size_t) y->length);
        buf->used += y->length;
        data = x->data;
    } else if (ybuf && y->data == (uint8_t *) (ybuf + 1) + ybuf->front && x->length <= ybuf->front) {
        buf = ybuf;
        buf->front -= x->length;
        data = (uint8_t *) (buf + 1) + buf->front;
        memcpy(data, x->data, (size_t) x->length);
    } else {
        int32_t capacity = n < 16 ? 32 : n > INT32_MAX / 2 ? n : n * 2;
        int32_t room = capacity - n;
        int32_t front = x->length < y->length ? room - room / 4 : room / 4;
        buf = geng_alloc_atomic(sizeof *buf + (size_t) capacity, GENG_HEADER_RAW(sizeof *buf + (size_t) capacity));
        buf->front = front;
        buf->used = front + n;
        buf->capacity = capacity;
        buf->pad = 0;
        data = (uint8_t *) (buf + 1) + front;
        memcpy(data, x->data, (size_t) x->length);
        memcpy(data + x->length, y->data, (size_t) y->length);
    }
    /* Made after the buffer, so that a collection in that allocation never
     * sees it half built (D561). */
    geng_bytes *it = geng_alloc(sizeof *it, GENG_HEADER_BYTES(sizeof *it));
    it->length = n;
    int32_t xs = geng_str_counted(x), ys = geng_str_counted(y);
    it->pad = xs >= 0 && ys >= 0 ? (int32_t) ((uint32_t) (xs + ys) + 1u) : 0;
    it->data = data;
    it->buffer = buf;
    it->block = NULL;
    return it;
}

/* A string of one ASCII character is the runtime's own, one of 128 (D779),
 * as V8 shares its one-character strings: `String.toArray`'s and
 * `graphemes`' results cost a slot each. Bytes' slices are views still, a
 * bytes transient's being written in place. */
static inline void *geng_prim_str_slice(void *s, int32_t from, int32_t to) {
    geng_bytes *x = s;
    if (to - from == 1 && x->data[from] < 0x80) return &geng_one_ascii[x->data[from]];
    return geng_bytes_view(x, from, to);
}
static inline int32_t geng_prim_str_eq(void *a, void *b) { return GENG_BOOL(geng_string_equal(a, b)); }

/* UTF-8's byte order is codepoint order (D8, §T13), a prefix first. */
static inline int32_t geng_prim_str_cmp(void *a, void *b) {
    geng_bytes *x = a;
    geng_bytes *y = b;
    int32_t n = x->length < y->length ? x->length : y->length;
    int c = n == 0 ? 0 : memcmp(x->data, y->data, (size_t) n);
    if (c != 0) return c < 0 ? -1 : 1;
    return x->length == y->length ? 0 : x->length < y->length ? -1 : 1;
}

static inline void *geng_prim_str_from_codepoints(void *array) {
    geng_array *a = array;
    const int32_t *cs = (const int32_t *) GENG_ITEMS(a);
    if (a->length == 1 && (uint32_t) cs[0] < 0x80) return &geng_one_ascii[cs[0]];
    int32_t n = 0;
    uint8_t scratch[4];
    for (int32_t k = 0; k < a->length; k++) n += geng_utf8_encode((uint32_t) cs[k], scratch);
    geng_bytes *it = geng_bytes_new(n);
    int32_t at = 0;
    for (int32_t k = 0; k < a->length; k++) at += geng_utf8_encode((uint32_t) cs[k], it->data + at);
    return it;
}

static inline void *geng_prim_str_to_utf8(void *s) { return s; }
static inline void *geng_prim_str_from_utf8(void *b) { return b; }

/* Strict UTF-8, as `TextDecoder`'s `fatal` mode: no overlong form, no
 * surrogate, nothing past U+10FFFF, no truncated sequence (D209). */
static inline int32_t geng_prim_str_utf8_valid(void *b) {
    geng_bytes *x = b;
    const uint8_t *p = x->data;
    int32_t n = x->length;
    for (int32_t k = 0; k < n;) {
        uint32_t c = p[k];
        int32_t len;
        uint32_t min;
        if (c < 0x80) { k++; continue; }
        else if (c >= 0xC2 && c <= 0xDF) { len = 2; min = 0x80; c &= 0x1F; }
        else if (c >= 0xE0 && c <= 0xEF) { len = 3; min = 0x800; c &= 0x0F; }
        else if (c >= 0xF0 && c <= 0xF4) { len = 4; min = 0x10000; c &= 0x07; }
        else return GENG_FALSE;
        if (k + len > n) return GENG_FALSE;
        for (int32_t j = 1; j < len; j++) {
            if ((p[k + j] & 0xC0) != 0x80) return GENG_FALSE;
            c = (c << 6) | (p[k + j] & 0x3F);
        }
        if (c < min || c > 0x10FFFF || (c >= 0xD800 && c <= 0xDFFF)) return GENG_FALSE;
        k += len;
    }
    return GENG_TRUE;
}

static inline int32_t geng_prim_str_end(void *s) { return ((geng_bytes *) s)->length; }

static inline int32_t geng_clamp(int32_t n, int32_t len) { return n < 0 ? 0 : n > len ? len : n; }

static inline int geng_bytes_at(const geng_bytes *s, const geng_bytes *needle, int32_t k) {
    return memcmp(s->data + k, needle->data, (size_t) needle->length) == 0;
}

/* -1 when absent, and an empty needle found at the clamped offset, as
 * `indexOf` answers. */
static inline int32_t geng_prim_str_find(void *s, void *needle, int32_t from) {
    geng_bytes *x = s;
    geng_bytes *y = needle;
    int32_t at = geng_clamp(from, x->length);
    if (y->length == 0) return at;
    if (y->length > x->length - at) return -1;
    /* memchr finds each place the first byte is, and only there are the rest
     * compared (m3-closeout.md §CL18). */
    const uint8_t *p = x->data + at;
    const uint8_t *last = x->data + (x->length - y->length);
    while (p <= last) {
        p = memchr(p, y->data[0], (size_t) (last - p) + 1);
        if (p == NULL) return -1;
        if (memcmp(p + 1, y->data + 1, (size_t) y->length - 1) == 0) return (int32_t) (p - x->data);
        p++;
    }
    return -1;
}

/* The last match whose start is at or before `from`, which may end past it:
 * `lastIndexOf`, overlapping matches included (§BM19.8). */
static inline int32_t geng_prim_str_find_last(void *s, void *needle, int32_t from) {
    geng_bytes *x = s;
    geng_bytes *y = needle;
    int32_t at = geng_clamp(from, x->length);
    if (y->length == 0) return at;
    int32_t k = at + y->length > x->length ? x->length - y->length : at;
    for (; k >= 0; k--) {
        if (geng_bytes_at(x, y, k)) return k;
    }
    return -1;
}

/* §Z3's one conversion, to the codepoint index D8's API speaks in. */
static inline int32_t geng_prim_str_offset_to_index(void *s, int32_t offset) {
    /* A string counted to be all ASCII has its index at its offset (D778). */
    if (geng_str_counted(s) == ((geng_bytes *) s)->length) return offset;
    return geng_utf8_count(((geng_bytes *) s)->data, offset);
}

static inline int32_t geng_prim_str_next(void *s, int32_t offset) {
    uint8_t c = ((geng_bytes *) s)->data[offset];
    return offset + (c < 0x80 ? 1 : c < 0xE0 ? 2 : c < 0xF0 ? 3 : 4);
}

static inline int32_t geng_prim_str_prev(void *s, int32_t offset) {
    const uint8_t *p = ((geng_bytes *) s)->data;
    int32_t k = offset - 1;
    while ((p[k] & 0xC0) == 0x80) k--;
    return k;
}

static inline int32_t geng_prim_str_char_at(void *s, int32_t offset) {
    int32_t k = offset;
    return geng_utf8_decode(((geng_bytes *) s)->data, &k);
}

/* D210: a decimal in R5's grammar to the nearest `Float`. glibc's `strtod` is
 * correctly rounded in the `C` locale a program starts in and never leaves
 * (§NA9, D490), and it reads every shape R5's grammar allows -- `1.`, `.5`,
 * `+1`, `Infinity` -- answering an infinity on overflow and zero on
 * underflow, as `Number` does. */
static inline double geng_prim_f64_from_decimal(void *s) {
    geng_bytes *x = s;
    /* At most 15 digits, an optional `-`, at most one point and no exponent:
     * the digits are an integer below 2^53 and the power of ten at most 10^15,
     * both exact as doubles, so one division is the correctly rounded answer
     * (Clinger's fast path) and the copy and `strtod` are skipped, which were
     * a tenth of a wide JSON object's decode (D777, m3-closeout.md §CL18). */
    if (x->length <= 17) {
        static const double tens[16] = {1e0, 1e1, 1e2,  1e3,  1e4,  1e5,  1e6,  1e7,
                                        1e8, 1e9, 1e10, 1e11, 1e12, 1e13, 1e14, 1e15};
        const uint8_t *p = x->data, *end = p + x->length;
        int negative = p < end && *p == '-';
        p += negative;
        uint64_t digits = 0;
        int count = 0, point = -1;
        for (; p < end; p++) {
            if (*p >= '0' && *p <= '9') {
                digits = digits * 10 + (uint64_t) (*p - '0');
                count++;
            } else if (*p == '.' && point < 0) {
                point = count;
            } else {
                break;
            }
        }
        if (p == end && count > 0 && count <= 15) {
            double it = (double) digits / tens[point < 0 ? 0 : count - point];
            return negative ? -it : it;
        }
    }
    char *text = geng_alloc_atomic((size_t) x->length + 1, GENG_HEADER_RAW((size_t) x->length + 1));
    memcpy(text, x->data, (size_t) x->length);
    text[x->length] = 0;
    return strtod(text, NULL);
}

/* The folds call a Geng closure of a `Char` and the accumulator, through an
 * apply of their own: the program's `geng_apply_` helpers are the program's,
 * and a closure here may take the two arguments at once, one at a time, or,
 * when the accumulator is itself a function, more. */
#define GENG_FOLD(S, T)                                                                                          \
    static inline T geng_fold_apply_##S(void *f, int32_t c, T acc) {                                             \
        geng_closure *k = f;                                                                                     \
        if (k->info->arity == 2) return ((T(*)(void *, int32_t, T)) k->code)(f, c, acc);                         \
        if (k->info->arity == 1) {                                                                               \
            geng_closure *g = ((void *(*) (void *, int32_t)) k->code)(f, c);                                     \
            if (g->info->arity == 1) return ((T(*)(void *, T)) g->code)(g, acc);                                 \
        }                                                                                                        \
        geng_crash("a fold's function of the wrong arity");                                                      \
    }                                                                                                            \
    static inline T geng_prim_str_foldl_##S(void *s, T acc, void *f) {                                           \
        geng_bytes *x = s;                                                                                       \
        for (int32_t k = 0; k < x->length;) acc = geng_fold_apply_##S(f, geng_utf8_decode(x->data, &k), acc);   \
        return acc;                                                                                              \
    }                                                                                                            \
    static inline T geng_prim_str_foldr_##S(void *s, T acc, void *f) {                                           \
        geng_bytes *x = s;                                                                                       \
        int32_t end = x->length;                                                                                 \
        while (end > 0) {                                                                                        \
            int32_t start = end - 1;                                                                             \
            while ((x->data[start] & 0xC0) == 0x80) start--;                                                     \
            int32_t k = start;                                                                                   \
            acc = geng_fold_apply_##S(f, geng_utf8_decode(x->data, &k), acc);                                    \
            end = start;                                                                                         \
        }                                                                                                        \
        return acc;                                                                                              \
    }

GENG_FOLD(I1, int8_t)
GENG_FOLD(I2, int16_t)
GENG_FOLD(I4, int32_t)
GENG_FOLD(I8, int64_t)
GENG_FOLD(F4, float)
GENG_FOLD(F8, double)
GENG_FOLD(U, geng_unit)
GENG_FOLD(P, void *)

/* ---- BytesOp (D233) -------------------------------------------------------- *
 *
 * A `Bytes` is the `String` struct, a slice is a view, and equality is
 * content (core#137). A bytes transient is a `Bytes` written in place and
 * handed over as it is by `bt_to_bytes`, as JavaScript's `DataView` is. */

static inline int32_t geng_prim_bytes_length(void *b) { return ((geng_bytes *) b)->length; }
static inline int8_t geng_prim_bytes_get_u8(void *b, int32_t i) { return (int8_t) ((geng_bytes *) b)->data[i]; }
static inline void *geng_prim_bytes_slice(void *b, int32_t from, int32_t to) { return geng_bytes_view(b, from, to); }
static inline int32_t geng_prim_bytes_eq(void *a, void *b) { return GENG_BOOL(geng_string_equal(a, b)); }

/* A size below 0 stands for one past 2^31 - 1 (D863, m4-refine.md §RF32). */
static inline void *geng_prim_bt_new(int32_t size) {
    if (size < 0) geng_crash("Error: Bytes: the result is longer than 2^31 - 1 bytes");
    geng_bytes *it = geng_bytes_new(size);
    memset(it->data, 0, (size_t) size);
    return it;
}

static inline void *geng_prim_bt_set_u8(void *t, int32_t i, int32_t v) {
    ((geng_bytes *) t)->data[i] = (uint8_t) v;
    return t;
}

static inline void *geng_prim_bt_set_bytes(void *t, int32_t i, void *b) {
    geng_bytes *y = b;
    if (y->length > 0) memcpy(((geng_bytes *) t)->data + i, y->data, (size_t) y->length);
    return t;
}

static inline void *geng_prim_bt_to_bytes(void *t) { return t; }

/* D863: the length `bt_new` was given, the checker's measure
 * `Bytes.Transient.length` (geng-lang m4-refine.md §RF32). */
static inline int32_t geng_prim_bt_length(void *t) { return ((geng_bytes *) t)->length; }

/* ---- ArrOp (D236) ---------------------------------------------------------- *
 *
 * A slice (geng.h, D703): `arr_append` writes in place where it can and
 * `arr_slice` answers a view, and `set`, `insert` and `remove` copy into an
 * exact array, as JavaScript's `with` and `toSpliced` copy. D239 puts every
 * bound in Geng, so an index here is in range and a splice bound clamped. The
 * three that take or give an element are named by its shape (D505). */

static inline geng_array *geng_array_like(geng_array *a, int32_t length) {
    return geng_array_alloc_unset(length, a->size, !a->pointers);
}

static inline int32_t geng_prim_arr_length(void *a) { return ((geng_array *) a)->length; }

/* An array is exact, its items in itself, or a view of a block's, an exact
 * array's or a buffer's (geng.h; D703, m3-pushlast.md §PL13). A view is
 * made after the block, so that a collection in that allocation never sees
 * the block half built (D561); `data` and `block` on the C stack pin both. */
static inline geng_array *geng_array_view_new(geng_array *block, char *data, int32_t length, geng_array *like) {
    geng_array_view *v = geng_alloc(sizeof *v, GENG_HEADER_ARRAY);
    v->a.length = length;
    v->a.size = like->size;
    v->a.pointers = like->pointers;
    v->a.form = GENG_ARRAY_VIEW;
    v->a.data = data;
    v->block = block;
    return &v->a;
}

/* The block `a`'s items are in. */
static inline geng_array *geng_array_block(geng_array *a) {
    return a->form == GENG_ARRAY_VIEW ? ((geng_array_view *) a)->block : a;
}

/* The block's whole length, in items: what a view of it keeps alive. */
static inline int32_t geng_array_span(geng_array *block) { return block->length; }

/* A view, O(1), unless it would keep more than four times what it holds alive
 * (Go's slice leak, D705) or is no larger than its own header: then a copy.
 * So a `dropFirst` walk copies about log4 n times and stays linear. */
static inline void *geng_prim_arr_slice(void *array, int32_t from, int32_t to) {
    geng_array *a = array;
    int32_t n = to - from;
    if (n == a->length) return a;
    geng_array *block = geng_array_block(a);
    if (n > 0 && (size_t) n * a->size > 16 && (int64_t) n * 4 >= geng_array_span(block))
        return geng_array_view_new(block, GENG_ITEMS(a) + (size_t) from * a->size, n, a);
    geng_array *it = geng_array_like(a, n);
    if (n > 0) memcpy(GENG_ITEMS(it), GENG_ITEMS(a) + (size_t) from * a->size, (size_t) n * a->size);
    return it;
}

/* Items written into a buffer that may be old: a young pointer among them is
 * remembered, as a transient's push is (geng.h). */
static inline void geng_array_written(geng_array *buf, char *at, int32_t n) {
    if (buf->pointers != 1 || geng_young(buf)) return;
    void **items = (void **) at;
    for (int32_t k = 0; k < n; k++) geng_write_barrier(buf, &items[k], items[k]);
}

/* D607 for an `Array`: `b` written in place past `a`'s end when `a` ends where
 * its buffer's written items end, or `a` before `b`'s start when `b` starts
 * where they start; otherwise both copied into a new buffer with room on the
 * longer one's side. */
static inline void *geng_prim_arr_append(void *x, void *y) {
    geng_array *a = x;
    geng_array *b = y;
    if (a->length == 0) return b;
    if (b->length == 0) return a;
    if ((int64_t) a->length + b->length > INT32_MAX) geng_crash("Array.append: the result is longer than 2^31 - 1 items");
    int32_t n = a->length + b->length;
    size_t size = a->size;
    geng_array *ablock = geng_array_block(a);
    geng_array *bblock = geng_array_block(b);
    geng_array_buffer *buf;
    char *data;
    if (ablock->form == GENG_ARRAY_BUFFER &&
        GENG_ITEMS(a) + (size_t) a->length * size == GENG_BUFFER_ITEMS(ablock) + (size_t) ((geng_array_buffer *) ablock)->used * size &&
        (int64_t) ((geng_array_buffer *) ablock)->used + b->length <= ablock->length) {
        buf = (geng_array_buffer *) ablock;
        char *at = GENG_BUFFER_ITEMS(buf) + (size_t) buf->used * size;
        memcpy(at, GENG_ITEMS(b), (size_t) b->length * size);
        buf->used += b->length;
        geng_array_written(&buf->a, at, b->length);
        data = GENG_ITEMS(a);
    } else if (bblock->form == GENG_ARRAY_BUFFER &&
               GENG_ITEMS(b) == GENG_BUFFER_ITEMS(bblock) + (size_t) ((geng_array_buffer *) bblock)->front * size &&
               a->length <= ((geng_array_buffer *) bblock)->front) {
        buf = (geng_array_buffer *) bblock;
        buf->front -= a->length;
        data = GENG_BUFFER_ITEMS(buf) + (size_t) buf->front * size;
        memcpy(data, GENG_ITEMS(a), (size_t) a->length * size);
        geng_array_written(&buf->a, data, a->length);
    } else {
        int32_t capacity = n < 4 ? 8 : n > INT32_MAX / 2 ? n : n * 2;
        int32_t room = capacity - n;
        int32_t front = a->length < b->length ? room - room / 4 : room / 4;
        size_t bytes = sizeof(geng_array_buffer) + (size_t) capacity * size;
        buf = a->pointers ? geng_alloc(bytes, GENG_HEADER_ARRAY) : geng_alloc_atomic(bytes, GENG_HEADER_ARRAY);
        buf->a.length = capacity;
        buf->a.size = (uint16_t) size;
        buf->a.pointers = a->pointers;
        buf->a.form = GENG_ARRAY_BUFFER;
        buf->a.data = GENG_BUFFER_ITEMS(buf);
        buf->front = front;
        buf->used = front + n;
        data = GENG_BUFFER_ITEMS(buf) + (size_t) front * size;
        memcpy(data, GENG_ITEMS(a), (size_t) a->length * size);
        memcpy(data + (size_t) a->length * size, GENG_ITEMS(b), (size_t) b->length * size);
    }
    return geng_array_view_new(&buf->a, data, n, a);
}

static inline void *geng_prim_arr_remove(void *array, int32_t i) {
    geng_array *a = array;
    geng_array *it = geng_array_like(a, a->length - 1);
    memcpy(GENG_ITEMS(it), GENG_ITEMS(a), (size_t) i * a->size);
    memcpy(GENG_ITEMS(it) + (size_t) i * a->size, GENG_ITEMS(a) + (size_t) (i + 1) * a->size, (size_t) (a->length - i - 1) * a->size);
    return it;
}

/* The transient's fast paths, inlined into the loops that call them, which
 * the compiler stops doing once they are this long. */
#define GENG_TR_INLINE static inline __attribute__((always_inline))

/* ---- TransientOp (D236, C7, D903) ------------------------------------------ *
 *
 * JavaScript's `_ArrayPrim_Transient`, transcribed (geng.h). A write through
 * the buffer's owner writes in place and passes the owner on to the handle it
 * answers, the handle it was given recording the item it replaced; any other
 * write copies first (D903, m4-visiterm.md §VA10). `tr_new`'s argument is a
 * capacity hint, and a buffer learns its element's size from the first write,
 * since `tr_new` is not told it. */

GENG_TR_INLINE geng_transient *geng_transient_new(int32_t live, int32_t state, void *link, int32_t depth, int pointers) {
    geng_header header = GENG_HEADER_WORDS(geng_transient) | GENG_HEADER_POINTER(geng_transient, owner) |
                         GENG_HEADER_POINTER(geng_transient, link);
    if (pointers) header |= GENG_HEADER_POINTER(geng_transient, undo);
#ifdef GENG_NO_NURSERY
    geng_transient *it = geng_alloc(sizeof *it, header);
    it->epoch = 0;
#else
    /* GENG_ALLOC_INLINE's, but that one the slow path allocates old is given
     * the epoch before, so that a handle of this epoch is always young. */
    geng_transient *it;
    size_t take = GENG_BODY(sizeof *it) + 8;
    char *at = geng_nursery_next;
    if (__builtin_expect(!GENG_STRESS_DUE() && take <= (size_t) (geng_nursery_limit - at), 1)) {
        geng_nursery_next = at + take;
        *(geng_header *) at = header;
        it = (geng_transient *) (at + 8);
        it->epoch = geng_nursery_epoch;
    } else {
        it = geng_alloc_slow(sizeof *it, header, 0);
        it->epoch = geng_young(it) ? geng_nursery_epoch : (uint16_t) (geng_nursery_epoch - 1);
    }
#endif
    it->live = live;
    it->state = state;
    it->owner = &geng_main_thread;
    it->link = link;
    it->depth = depth;
    /* `index` and `undo` are read once the handle is passed, which writes
     * them; a collection reads `undo` before then when it is a pointer. */
    if (pointers) it->undo.p = NULL;
    return it;
}

static inline void *geng_prim_tr_new(int32_t capacity) {
    return geng_transient_new(0, GENG_TR_OWNER, geng_array_alloc(capacity < 0 ? 0 : capacity, 0, 1), 0, 0);
}

static inline void *geng_prim_tr_from_array(void *a) {
    return geng_transient_new(((geng_array *) a)->length, GENG_TR_FROZEN, a, 0, 0);
}

/* `t` handed on to `next`, which a write into `t`'s buffer in place at
 * `index` answered (-1 for a push); the caller stores what the write replaces
 * in `t->undo`. */
static inline void geng_transient_pass(geng_transient *t, geng_transient *next, int32_t index) {
    t->state = GENG_TR_PASSED;
    t->link = next;
    t->index = index;
#ifndef GENG_NO_NURSERY
    /* One made this epoch is young (geng_transient_new). */
    if (t->epoch != geng_nursery_epoch) geng_write_barrier(t, &t->link, next);
#endif
}

/* The buffer at the end of a passed handle's links. */
static inline geng_array *geng_transient_buffer(geng_transient *t) {
    while (t->state >= GENG_TR_PASSED) t = t->link;
    return t->link;
}

/* A passed handle's items written into `into`, which has room for them: the
 * buffer at the end of its links, with the first record of each index from
 * `t` along them put back. */
static GENG_UNUSED void geng_transient_rebuild(geng_transient *t, geng_array *into) {
    geng_array *buffer = geng_transient_buffer(t);
    size_t size = buffer->size;
    int32_t live = t->live;
    char *items = GENG_ITEMS(into);
    if (live > 0) memcpy(items, GENG_ITEMS(buffer), (size_t) live * size);
    uint8_t *seen = calloc((size_t) live / 8 + 1, 1);
    if (seen == NULL) geng_crash("Array.Builder: no memory to copy an older builder into");
    for (geng_transient *h = t; h->state >= GENG_TR_PASSED; h = h->link) {
        int32_t first = h->index;
        int32_t run = h->state == GENG_TR_RANGE ? ((geng_array *) h->undo.p)->length : 1;
        char *from = h->state == GENG_TR_RANGE ? GENG_ITEMS(h->undo.p) : (char *) &h->undo;
        for (int32_t j = 0; j < run; j++) {
            int32_t i = first + j;
            if (i >= 0 && i < live && !(seen[i >> 3] & (1u << (i & 7)))) {
                seen[i >> 3] |= (uint8_t) (1u << (i & 7));
                memcpy(items + (size_t) i * size, from + (size_t) j * size, size);
            }
        }
    }
    free(seen);
    geng_array_written(into, items, live);
}

/* A passed handle given a buffer of its own, holding its items: frozen, its
 * links no longer followed or kept. */
static GENG_UNUSED void geng_transient_freeze(geng_transient *t) {
    geng_array *buffer = geng_transient_buffer(t);
    geng_array *own = geng_array_alloc_unset(t->live, buffer->size, !buffer->pointers);
    geng_transient_rebuild(t, own);
    t->state = GENG_TR_FROZEN;
    t->link = own;
    geng_write_barrier(t, &t->link, own);
}

/* A passed handle's walk to the buffer longer than this freezes it, so that
 * reading one handle many writes old costs its copy once, not the walk at
 * every read. */
#define GENG_TR_WALK 32

/* Where a passed handle's item `i` is: the first record of `i` from it along
 * its links, or the buffer at their end. */
static GENG_UNUSED char *geng_transient_find(geng_transient *t, int32_t i) {
    int32_t steps = 0;
    geng_transient *h = t;
    do {
        if (h->state == GENG_TR_PASSED) {
            if (h->index == i) return (char *) &h->undo;
        } else {
            geng_array *run = h->undo.p;
            if (i >= h->index && i - h->index < run->length) return GENG_ITEMS(run) + (size_t) (i - h->index) * run->size;
        }
        h = h->link;
        steps++;
    } while (h->state >= GENG_TR_PASSED);
    if (steps > GENG_TR_WALK) {
        geng_transient_freeze(t);
        h = t;
    }
    geng_array *buffer = h->link;
    return GENG_ITEMS(buffer) + (size_t) i * buffer->size;
}

/* A new buffer for a write at `index` that cannot be in place, holding `t`'s
 * items with room to double. An owner is frozen with its buffer, all of which
 * it copies; a passed handle's items are rebuilt. */
static GENG_UNUSED geng_array *geng_transient_copy(geng_transient *t, int32_t index, size_t size, int pointers) {
    geng_array *old = geng_transient_buffer(t);
    int owned = t->state == GENG_TR_OWNER && t->owner == &geng_main_thread;
    int32_t capacity = old->length > t->live ? old->length : t->live;
    /* Doubled in 64 bits: past 2^30 elements `capacity * 2` overflows. */
    if (capacity <= index) {
        int64_t doubled = (int64_t) capacity * 2;
        if (doubled > INT32_MAX) doubled = INT32_MAX;
        capacity = doubled > index ? (int32_t) doubled : index + 1;
    }
    if (capacity < 4) capacity = 4;
    geng_array *fresh = geng_array_alloc_unset(capacity, size, !pointers);
    old = geng_transient_buffer(t);
    int32_t keep = old->size != size ? 0 : owned ? old->length : t->live;
    if (keep > 0 && t->state == GENG_TR_PASSED) geng_transient_rebuild(t, fresh);
    else if (keep > 0) memcpy(GENG_ITEMS(fresh), GENG_ITEMS(old), (size_t) keep * size);
    /* What it does not hold yet a collection must not read as pointers. */
    if (pointers) memset(GENG_ITEMS(fresh) + (size_t) keep * size, 0, (size_t) (capacity - keep) * size);
    if (owned) t->state = GENG_TR_FROZEN;
    return fresh;
}

/* A buffer past this many bytes, a quarter of the nursery's default budget,
 * is written in place through an owner a collection has seen. */
#define GENG_TR_COPY_SEEN ((size_t) 1 << 20)

/* Whether a write at `index` of an item of `size` bytes goes into `t`'s own
 * buffer in place: `t` owns it, it has room and holds items of the shape, and
 * fewer handles than it has room for items have passed it on since it was
 * made. Otherwise the write goes into `geng_transient_copy`'s, once in as many
 * writes as the buffer has room for: an item copied a write at most.
 *
 * The bound is what keeps an older handle from costing more than its buffer.
 * Without it one that something still holds keeps every handle after it alive
 * through its links, a word of the stack left pointing at it being enough:
 * a promoted or pinned handle would have each minor collection promote all
 * the handles the loop made since the last, and a top-level builder would
 * keep the whole history of the builders made from it (§VA10).
 *
 * An owner a collection has seen copies too, up to GENG_TR_COPY_SEEN bytes:
 * passed on, it would link an object that outlived the collection to the
 * young handles after it, which the next collection would promote for the
 * link alone whether or not anything still read it, and on a screen of row
 * builders that is every row's handles, each collection. The copy costs the
 * buffer once a collection a builder is written in. */
GENG_TR_INLINE int geng_transient_in_place(geng_transient *t, int32_t index, size_t size, int pointers) {
    if (t->state != GENG_TR_OWNER || t->owner != &geng_main_thread) return 0;
    geng_array *own = t->link;
    if (own->size != size || own->pointers != pointers || own->length <= index || t->depth >= own->length) return 0;
#ifdef GENG_NO_NURSERY
    return 1;
#else
    return t->epoch == geng_nursery_epoch || (size_t) own->length * own->size > GENG_TR_COPY_SEEN;
#endif
}

/* `geng_transient_in_place` for a write of a run that ends at `end` and
 * records `cost` items (D904, m4-visiterm.md §VA11): the buffer must have
 * room for all of it, and its depth counts the items recorded, so that an
 * older handle something holds keeps at most the buffer's length of them. */
static inline int geng_transient_run_in_place(geng_transient *t, int32_t end, int32_t cost, size_t size, int pointers) {
    if (t->state != GENG_TR_OWNER || t->owner != &geng_main_thread) return 0;
    geng_array *own = t->link;
    if (own->size != size || own->pointers != pointers || own->length < end || t->depth > own->length - cost) return 0;
#ifdef GENG_NO_NURSERY
    return 1;
#else
    return t->epoch == geng_nursery_epoch || (size_t) own->length * own->size > GENG_TR_COPY_SEEN;
#endif
}

/* A write of `count` items at `index`, which is at most `t`'s length, past
 * which the write lengthens it as a push does: the buffer the caller writes
 * them into, and in `*out` the handle the write answers. In place, `t`
 * records the items below its length the write replaces: one in itself, as
 * `tr_set`'s write does, and more in a `RANGE` record between it and the
 * new handle. Otherwise `t`'s items are copied first. */
static GENG_UNUSED geng_array *geng_transient_run(geng_transient *t, int32_t index, int32_t count, size_t size, int pointers,
                                                  geng_transient **out) {
    int32_t live = t->live;
    int64_t reach = (int64_t) index + count;
    if (reach > INT32_MAX) geng_crash("Array.Builder: a builder of more than 2147483647 elements");
    int32_t end = (int32_t) reach;
    int32_t over = (end < live ? end : live) - index;
    if (over < 0) over = 0;
    int32_t cost = over > 1 ? over : 1;
    int32_t after = end > live ? end : live;
    if (geng_transient_run_in_place(t, end, cost, size, pointers)) {
        geng_array *buffer = t->link;
        geng_transient *it = geng_transient_new(after, GENG_TR_OWNER, buffer, t->depth + cost, pointers);
        char *replaced = GENG_ITEMS(buffer) + (size_t) index * size;
        if (over == 1) {
            memcpy(&t->undo, replaced, size);
            if (pointers) geng_write_barrier(t, &t->undo.p, t->undo.p);
            geng_transient_pass(t, it, index);
        } else if (over > 1) {
            geng_array *saved = geng_array_alloc_unset(over, size, !pointers);
            memcpy(GENG_ITEMS(saved), GENG_ITEMS(buffer) + (size_t) index * size, (size_t) over * size);
            geng_array_written(saved, GENG_ITEMS(saved), over);
            geng_transient *record = geng_transient_new(live, GENG_TR_RANGE, it, 0, 1);
            record->index = index;
            record->undo.p = saved;
            geng_write_barrier(record, &record->undo.p, saved);
            geng_write_barrier(record, &record->link, it);
            geng_transient_pass(t, record, -1);
        } else {
            geng_transient_pass(t, it, -1);
        }
        *out = it;
        return buffer;
    }
    geng_array *buffer = geng_transient_copy(t, end - 1, size, pointers);
    *out = geng_transient_new(after, GENG_TR_OWNER, buffer, 0, pointers);
    return buffer;
}

/* `tr_set_array`'s items, as many as the array holds, at `index` (D904).
 * Its element's size and shape are the array's, as `arr_append`'s are. */
static inline void *geng_prim_tr_set_array(void *transient, int32_t index, void *array) {
    geng_transient *t = transient;
    geng_array *a = array;
    int32_t n = a->length;
    if (n == 0) return t;
    geng_transient *it;
    geng_array *buffer = geng_transient_run(t, index, n, a->size, a->pointers, &it);
    char *at = GENG_ITEMS(buffer) + (size_t) index * a->size;
    memmove(at, GENG_ITEMS(a), (size_t) n * a->size);
    geng_array_written(buffer, at, n);
    return it;
}

/* `copyWithin`'s move of `n` items from `from` to `to`, both runs within the
 * length (D904): a `memmove`, which reads before it writes where they
 * overlap, into the buffer the run is written to, which holds `t`'s items
 * whether it is `t`'s own or a copy. */
static inline void *geng_prim_tr_copy_within(void *transient, int32_t to, int32_t from, int32_t n) {
    geng_transient *t = transient;
    if (n <= 0 || to == from) return t;
    geng_array *old = geng_transient_buffer(t);
    size_t size = old->size;
    int pointers = old->pointers;
    geng_transient *it;
    geng_array *buffer = geng_transient_run(t, to, n, size, pointers, &it);
    char *items = GENG_ITEMS(buffer);
    memmove(items + (size_t) to * size, items + (size_t) from * size, (size_t) n * size);
    geng_array_written(buffer, items + (size_t) to * size, n);
    return it;
}

static inline int32_t geng_prim_tr_length(void *t) { return ((geng_transient *) t)->live; }

/* The owner hands its buffer out, which nothing writes after; any other
 * handle answers a copy, a passed one freezing on it. */
static inline void *geng_prim_tr_to_array(void *transient) {
    geng_transient *t = transient;
    if (t->state == GENG_TR_OWNER && t->owner == &geng_main_thread) {
        t->state = GENG_TR_FROZEN;
        geng_array_shrink(t->link, t->live);
        return t->link;
    }
    if (t->state == GENG_TR_PASSED) {
        geng_transient_freeze(t);
        return t->link;
    }
    geng_array *buffer = t->link;
    geng_array *it = geng_array_alloc_unset(t->live, buffer->size, !buffer->pointers);
    buffer = t->link;
    if (t->live > 0) memcpy(GENG_ITEMS(it), GENG_ITEMS(buffer), (size_t) t->live * buffer->size);
    return it;
}

/* The primitives that take or give an element, one per shape (D505). A
 * transient's buffer may be old by the time it is written, so a pointer
 * written into it passes the nursery's barrier (geng.h, D561). */
#define GENG_BARRIER_I1(buffer, slot, v) ((void) 0)
#define GENG_BARRIER_I2(buffer, slot, v) ((void) 0)
#define GENG_BARRIER_I4(buffer, slot, v) ((void) 0)
#define GENG_BARRIER_I8(buffer, slot, v) ((void) 0)
#define GENG_BARRIER_F4(buffer, slot, v) ((void) 0)
#define GENG_BARRIER_F8(buffer, slot, v) ((void) 0)
#define GENG_BARRIER_U(buffer, slot, v) ((void) 0)
#define GENG_BARRIER_P(buffer, slot, v) geng_write_barrier((buffer), (slot), (v))
#define GENG_ELEMENT(S, T, POINTERS)                                                                         \
    static inline T geng_prim_arr_get_##S(void *a, int32_t i) { return ((T *) GENG_ITEMS(a))[i]; }           \
    static inline void *geng_prim_arr_set_##S(void *array, int32_t i, T v) {                                 \
        geng_array *a = array;                                                                               \
        geng_array *it = geng_array_alloc_unset(a->length, sizeof(T), !(POINTERS));                          \
        memcpy(GENG_ITEMS(it), GENG_ITEMS(a), (size_t) a->length * sizeof(T));                               \
        ((T *) GENG_ITEMS(it))[i] = v;                                                                       \
        return it;                                                                                           \
    }                                                                                                        \
    static inline void *geng_prim_arr_insert_##S(void *array, int32_t i, T v) {                              \
        geng_array *a = array;                                                                               \
        geng_array *it = geng_array_alloc_unset(a->length + 1, sizeof(T), !(POINTERS));                      \
        T *from = (T *) GENG_ITEMS(a);                                                                       \
        T *to = (T *) GENG_ITEMS(it);                                                                        \
        if (i > 0) memcpy(to, from, (size_t) i * sizeof(T));                                                 \
        to[i] = v;                                                                                           \
        if (a->length > i) memcpy(to + i + 1, from + i, (size_t) (a->length - i) * sizeof(T));               \
        return it;                                                                                           \
    }                                                                                                        \
    GENG_TR_INLINE T geng_prim_tr_get_##S(void *transient, int32_t i) {                                      \
        geng_transient *t = transient;                                                                       \
        if (__builtin_expect(t->state < GENG_TR_PASSED, 1))                                                  \
            return ((T *) GENG_ITEMS((geng_array *) t->link))[i];                                            \
        T v;                                                                                                 \
        memcpy(&v, geng_transient_find(t, i), sizeof(T));                                                    \
        return v;                                                                                            \
    }                                                                                                        \
    GENG_TR_INLINE void *geng_prim_tr_push_##S(void *transient, T v) {                                       \
        geng_transient *t = transient;                                                                       \
        int in_place = geng_transient_in_place(t, t->live, sizeof(T), POINTERS);                             \
        geng_array *buffer = in_place ? t->link : geng_transient_copy(t, t->live, sizeof(T), POINTERS);      \
        int32_t depth = in_place ? t->depth + 1 : 0;                                                         \
        geng_transient *it = geng_transient_new(t->live + 1, GENG_TR_OWNER, buffer, depth, POINTERS);        \
        if (in_place) geng_transient_pass(t, it, -1);                                                        \
        T *slot = (T *) GENG_ITEMS(buffer) + t->live;                                                        \
        *slot = v;                                                                                           \
        GENG_BARRIER_##S(buffer, slot, v);                                                                   \
        return it;                                                                                           \
    }                                                                                                        \
    GENG_TR_INLINE void *geng_prim_tr_set_##S(void *transient, int32_t i, T v) {                             \
        geng_transient *t = transient;                                                                       \
        int in_place = geng_transient_in_place(t, i, sizeof(T), POINTERS);                                   \
        geng_array *buffer = in_place ? t->link : geng_transient_copy(t, i, sizeof(T), POINTERS);            \
        int32_t depth = in_place ? t->depth + 1 : 0;                                                         \
        geng_transient *it = geng_transient_new(t->live, GENG_TR_OWNER, buffer, depth, POINTERS);            \
        T *slot = (T *) GENG_ITEMS(buffer) + i;                                                              \
        if (in_place) {                                                                                      \
            memcpy(&t->undo, slot, sizeof(T));                                                               \
            GENG_BARRIER_##S(t, (T *) &t->undo, *slot);                                                      \
            geng_transient_pass(t, it, i);                                                                   \
        }                                                                                                    \
        *slot = v;                                                                                           \
        GENG_BARRIER_##S(buffer, slot, v);                                                                   \
        return it;                                                                                           \
    }                                                                                                        \
    static inline void *geng_prim_tr_fill_##S(void *transient, int32_t i, int32_t n, T v) {                 \
        geng_transient *t = transient;                                                                       \
        if (n <= 0) return t;                                                                                \
        geng_transient *it;                                                                                  \
        geng_array *buffer = geng_transient_run(t, i, n, sizeof(T), POINTERS, &it);                          \
        T *slot = (T *) GENG_ITEMS(buffer) + i;                                                              \
        for (int32_t k = 0; k < n; k++) slot[k] = v;                                                         \
        geng_array_written(buffer, (char *) slot, n);                                                        \
        return it;                                                                                           \
    }                                                                                                        \
    /* `f` is called through its adapter, and may allocate past a minor                                      \
     * collection: the buffer stays where it is, since this frame points at                                  \
     * it, and each item it is given passes the barrier. */                                                   \
    static inline void *geng_prim_tr_generate_##S(void *transient, int32_t first, int32_t n, void *f,        \
                                                  geng_adapter *adapter) {                                   \
        geng_transient *t = transient;                                                                       \
        if (n <= 0) return t;                                                                                \
        int32_t live = t->live;                                                                              \
        geng_transient *it;                                                                                  \
        geng_array *buffer = geng_transient_run(t, live, n, sizeof(T), POINTERS, &it);                       \
        for (int32_t k = 0; k < n; k++) {                                                                    \
            geng_slot arg = geng_slot_I4((int32_t) ((uint32_t) first + (uint32_t) k));                       \
            geng_slot answer = adapter->call(f, &arg);                                                       \
            T v = geng_get_##S(answer);                                                                      \
            (void) answer;                                                                                   \
            T *slot = (T *) GENG_ITEMS(buffer) + live + k;                                                   \
            *slot = v;                                                                                       \
            GENG_BARRIER_##S(buffer, slot, v);                                                               \
        }                                                                                                    \
        return it;                                                                                           \
    }

GENG_ELEMENT(I1, int8_t, 0)
GENG_ELEMENT(I2, int16_t, 0)
GENG_ELEMENT(I4, int32_t, 0)
GENG_ELEMENT(I8, int64_t, 0)
GENG_ELEMENT(F4, float, 0)
GENG_ELEMENT(F8, double, 0)
GENG_ELEMENT(U, geng_unit, 0)
GENG_ELEMENT(P, void *, 1)

/* ---- TaskOp (§E18, D507, §NA24) ---------------------------------------------
 *
 * Each builds a node for `geng_rt.c`'s scheduler. A value going in is made a
 * slot here, by the shape the primitive is named for (D505); a Geng function
 * comes with the adapter `Low` had the program generate for its shapes at
 * the call site, passed as a `geng_adapter *`. */

#define GENG_TASK_VALUE(S, T)                                                                              \
    static inline void *geng_prim_task_succeed_##S(T v) { return geng_task_succeed(geng_slot_##S(v)); }     \
    static inline void *geng_prim_task_fail_##S(T e) { return geng_task_fail(geng_slot_##S(e)); }           \
    static inline void *geng_prim_task_concurrent_##S(void *tasks) { return geng_task_concurrent(tasks, GENG_##S); } \
    static inline void *geng_prim_task_parallel_##S(void *tasks) { return geng_task_concurrent(tasks, GENG_##S); }   \
    static inline void *geng_prim_source_new_##S(void) { return geng_source_new(GENG_##S); }

GENG_TASK_VALUE(I1, int8_t)
GENG_TASK_VALUE(I2, int16_t)
GENG_TASK_VALUE(I4, int32_t)
GENG_TASK_VALUE(I8, int64_t)
GENG_TASK_VALUE(F4, float)
GENG_TASK_VALUE(F8, double)
GENG_TASK_VALUE(U, geng_unit)
GENG_TASK_VALUE(P, void *)

/* ---- debug_log (S8, D640) ---------------------------------------------------
 *
 * The line `Debug.log` rendered, on standard error, and the value, in
 * whichever shape it has. `Print` computes a call to one into a temporary
 * first, so logs keep the order their arguments' calls have (D506). */

#define GENG_DEBUG_LOG(S, T)                                                     \
    static inline T geng_prim_debug_log_##S(void *line, T v) {                    \
        geng_debug_log(line);                                                    \
        return v;                                                                \
    }

GENG_DEBUG_LOG(I1, int8_t)
GENG_DEBUG_LOG(I2, int16_t)
GENG_DEBUG_LOG(I4, int32_t)
GENG_DEBUG_LOG(I8, int64_t)
GENG_DEBUG_LOG(F4, float)
GENG_DEBUG_LOG(F8, double)
GENG_DEBUG_LOG(U, geng_unit)
GENG_DEBUG_LOG(P, void *)

static inline void *geng_prim_task_and_then(void *k, void *t, void *adapter) { return geng_task_and_then(k, adapter, t); }
static inline void *geng_prim_task_on_error(void *k, void *t, void *adapter) { return geng_task_on_error(k, adapter, t); }
static inline void *geng_prim_task_map(void *f, void *t, void *adapter) { return geng_task_map(f, adapter, t); }

static inline void *geng_prim_task_map2(void *f, void *a, void *b, void *adapter) {
    return geng_task_map2(f, adapter, a, b);
}

static inline void *geng_prim_task_bracket(void *acquire, void *release, void *use, void *release_adapter, void *use_adapter) {
    return geng_task_bracket(acquire, release, release_adapter, use, use_adapter);
}

static inline void *geng_prim_task_race(void *first, void *rest) { return geng_task_race(first, rest); }
static inline void *geng_prim_task_spawn(void *t) { return geng_task_spawn(t); }
static inline void *geng_prim_task_kill(void *process) { return geng_task_kill(process); }
static inline void *geng_prim_task_context(void) { return geng_task_context(); }
static inline void *geng_prim_task_with_context(void *context, void *t) { return geng_task_with_context(context, t); }
static inline void *geng_prim_source_next(void *source) { return geng_source_next(source); }
static inline void *geng_prim_source_close(void *source) { return geng_source_close(source); }

/* D582's owners (geng-lang m3-fold.md §FL10): one per entry to a loop the
 * transient pass took, never handed out twice. A node carries its owner in its
 * colour field's spare bits, 31 of them (D576), so once 2^31 - 1 are spent
 * every loop is given 0, which is no loop's: it copies, as `core` does without
 * the pass, and nothing wraps (m3-inplace.md §IP4). The count is 64 bits, so
 * it cannot wrap either, and atomic, so that it stays sound when more than one
 * thread runs Geng (concurrency-native.md §N7.1). The other three primitives
 * are written by the printer, one per layout of a `Dict` node
 * (`Geng.C.Print.dictHelper`). */
static inline int32_t geng_prim_dict_owner(void) {
    static uint64_t owners;
    uint64_t n = __atomic_add_fetch(&owners, 1, __ATOMIC_RELAXED);
    return n <= 0x7fffffffu ? (int32_t) n : 0;
}

#endif
