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

#if defined(__SSE2__)
#include <emmintrin.h>
#elif defined(__ARM_NEON)
#include <arm_neon.h>
#endif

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
/* geng-lang Dgmk14: the one bits of the pattern at each width, which clang
 * and gcc lower to `popcnt` where the target has it and to a short sequence
 * where it does not. */
static inline int32_t geng_prim_i32_popcnt(int32_t a) { return __builtin_popcount((uint32_t) a); }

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
static inline int64_t geng_prim_i64_popcnt(int64_t a) { return __builtin_popcountll((uint64_t) a); }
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
static inline int32_t geng_prim_u32_popcnt(int32_t a) { return __builtin_popcount((uint32_t) a); }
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
static inline int64_t geng_prim_u64_popcnt(int64_t a) { return __builtin_popcountll((uint64_t) a); }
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
#define GENG_APPEND_PLAIN 0
#define GENG_APPEND_U 1
#define GENG_APPEND_UU 2
void geng_u_outgrown(void *block);
void geng_u_outgrown_array(void *block);

/* D1056 (geng-lang m4-memory-proofs.md §MP12): the appends pass's two forms
 * share the ordinary append's body, `mode` a constant so that each is its own
 * code. `_u` is for a left operand the pass proved nothing else holds or reads
 * after, and a right one it did not; `_uu` is for both proved, and adopts as
 * the ordinary append does. A buffer either makes is marked as an
 * accumulator's (Dnene19, §MP19: an array's form GENG_ARRAY_BUFFER_OWN, a
 * string buffer's `pad` 1), and only a marked buffer the result does not keep
 * is given back, the left one's for `_u` and either for `_uu`, under D1051's
 * tests (`geng_u_outgrown`). So `_u` answers the right operand when the left
 * is empty, as the ordinary append does, unless the right's buffer is marked:
 * a marked right may be another accumulator's, and is copied. It never writes
 * into the right's front room. */
static inline __attribute__((always_inline)) void *geng_str_append_mode(void *a, void *b, int mode) {
    geng_bytes *x = a;
    geng_bytes *y = b;
    if (x->length == 0 && (mode != GENG_APPEND_U || y->buffer == NULL || y->buffer->pad != 1)) return b;
    if (y->length == 0) return a;
    if ((int64_t) x->length + y->length > INT32_MAX) geng_crash("String.append: the result is longer than 2^31 - 1 bytes");
    int32_t n = x->length + y->length;
    geng_buffer *buf = x->length > 0 ? x->buffer : NULL;
    geng_buffer *ybuf = y->buffer;
    geng_buffer *xbuf = buf;
    uint8_t *data;
    if (buf && x->data + x->length == (uint8_t *) (buf + 1) + buf->used && (int64_t) buf->used + y->length <= buf->capacity) {
        memcpy((uint8_t *) (buf + 1) + buf->used, y->data, (size_t) y->length);
        buf->used += y->length;
        data = x->data;
    } else if (mode != GENG_APPEND_U && ybuf && y->data == (uint8_t *) (ybuf + 1) + ybuf->front && x->length <= ybuf->front) {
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
        buf->pad = mode == GENG_APPEND_PLAIN ? 0 : 1;
        data = (uint8_t *) (buf + 1) + front;
        memcpy(data, x->data, (size_t) x->length);
        memcpy(data + x->length, y->data, (size_t) y->length);
    }
    if (mode != GENG_APPEND_PLAIN && xbuf && xbuf != buf && xbuf != ybuf && xbuf->pad == 1) geng_u_outgrown(xbuf);
    if (mode == GENG_APPEND_UU && ybuf && ybuf != buf && ybuf != xbuf && ybuf->pad == 1) geng_u_outgrown(ybuf);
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

static inline void *geng_prim_str_append(void *a, void *b) { return geng_str_append_mode(a, b, GENG_APPEND_PLAIN); }
static inline void *geng_prim_str_append_u(void *a, void *b) { return geng_str_append_mode(a, b, GENG_APPEND_U); }
static inline void *geng_prim_str_append_uu(void *a, void *b) { return geng_str_append_mode(a, b, GENG_APPEND_UU); }

/* D1059 (geng-lang m4-memory-proofs.md §MP16): the string in a buffer of its
 * own with room after it, at a loop's entry, so that the `_u` appends of the
 * rounds after it may write into it and give it back when they outgrow it:
 * nothing else holds or views it. An empty string has no buffer to give
 * back, and is answered as it is. */
static inline void *geng_prim_str_fresh(void *a) {
    geng_bytes *x = a;
    if (x->length == 0) return a;
    int32_t n = x->length;
    int32_t capacity = n < 16 ? 32 : n > INT32_MAX / 2 ? n : n * 2;
    geng_buffer *buf = geng_alloc_atomic(sizeof *buf + (size_t) capacity, GENG_HEADER_RAW(sizeof *buf + (size_t) capacity));
    buf->front = 0;
    buf->used = n;
    buf->capacity = capacity;
    buf->pad = 0;
    uint8_t *data = (uint8_t *) (buf + 1);
    memcpy(data, x->data, (size_t) n);
    /* Made after the buffer, as an append's result is (D561). */
    geng_bytes *it = geng_alloc(sizeof *it, GENG_HEADER_BYTES(sizeof *it));
    it->length = n;
    it->pad = x->pad;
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

/* D1052 (m4-memory-proofs.md §MP11): the strings with the separator between
 * each two, sized first and copied once, where a fold of appends copied the
 * result so far each time it outgrew its buffer. One string is itself, as an
 * append of an empty one is. The count is known when every piece's is.
 *
 * A first or last piece that is half the result or more may be an accumulator
 * being extended, `join "" [ acc, piece ]` in a fold. When there is room for
 * the rest beside it in its buffer, the join is appends, which write there.
 * When there is not, the copy leaves a quarter of the result as room on that
 * piece's side, so the next such join writes in place and the fold stays
 * linear. Sized exactly, it copied all of `acc` each time
 * (`library/string-build`'s `join-fold-pieces` did not finish at 4,096,000);
 * as appends whatever the room, a join of one large piece and a few small
 * ones copied the large one into a buffer twice its size. */
static inline void *geng_prim_str_join(void *sep, void *array) {
    geng_array *a = array;
    geng_bytes *s = sep;
    void **items = (void **) GENG_ITEMS(a);
    if (a->length == 0) return geng_bytes_new(0);
    if (a->length == 1) return items[0];
    int64_t n = (int64_t) s->length * (a->length - 1);
    int32_t ss = geng_str_counted(s);
    int64_t count = ss >= 0 ? (int64_t) ss * (a->length - 1) : -1;
    for (int32_t k = 0; k < a->length; k++) {
        geng_bytes *x = items[k];
        n += x->length;
        int32_t xs = geng_str_counted(x);
        if (count >= 0) count = xs >= 0 ? count + xs : -1;
    }
    if (n > INT32_MAX) geng_crash("String.join: the result is longer than 2^31 - 1 bytes");
    geng_bytes *first = items[0];
    geng_bytes *last = items[a->length - 1];
    int grows_first = (int64_t) first->length * 2 >= n;
    int grows_last = !grows_first && (int64_t) last->length * 2 >= n;
    geng_buffer *fb = first->buffer;
    geng_buffer *lb = last->buffer;
    if ((grows_first && fb && first->data + first->length == (uint8_t *) (fb + 1) + fb->used
         && (int64_t) fb->used + (n - first->length) <= fb->capacity)
        || (grows_last && lb && last->data == (uint8_t *) (lb + 1) + lb->front && n - last->length <= lb->front)) {
        void *acc = items[0];
        for (int32_t k = 1; k < a->length; k++) {
            if (s->length > 0) acc = geng_prim_str_append(acc, s);
            acc = geng_prim_str_append(acc, items[k]);
        }
        return acc;
    }
    geng_buffer *buf = NULL;
    geng_bytes *it = NULL;
    uint8_t *at;
    if (grows_first || grows_last) {
        int32_t capacity = n < 16 ? 32 : n > INT32_MAX - n / 4 ? (int32_t) n : (int32_t) (n + n / 4);
        int32_t room = capacity - (int32_t) n;
        int32_t front = grows_first ? room / 4 : room - room / 4;
        buf = geng_alloc_atomic(sizeof *buf + (size_t) capacity, GENG_HEADER_RAW(sizeof *buf + (size_t) capacity));
        buf->front = front;
        buf->used = front + (int32_t) n;
        buf->capacity = capacity;
        buf->pad = 0;
        at = (uint8_t *) (buf + 1) + front;
    } else {
        it = geng_bytes_new((int32_t) n);
        at = it->data;
    }
    uint8_t *data = at;
    for (int32_t k = 0; k < a->length; k++) {
        geng_bytes *x = items[k];
        if (k > 0 && s->length > 0) { memcpy(at, s->data, (size_t) s->length); at += s->length; }
        if (x->length > 0) { memcpy(at, x->data, (size_t) x->length); at += x->length; }
    }
    if (buf) {
        /* Made after the buffer, as `str_append`'s is (D561). */
        it = geng_alloc(sizeof *it, GENG_HEADER_BYTES(sizeof *it));
        it->length = (int32_t) n;
        it->pad = 0;
        it->data = data;
        it->buffer = buf;
        it->block = NULL;
    }
    if (count >= 0) geng_str_set_count(it, (int32_t) count);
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

/* Dnene27: `bytes_span_within b lo hi from stop`, the first index from
 * `from`, below `stop` and the length, whose byte is outside `lo..hi` (both
 * included); `from` when there is none to look at. A function of its own,
 * not inlined into the loop that calls it, so that how clang compiles a large
 * caller does not change it; 16 bytes a step where the machine has SSE2 or
 * NEON, a byte's value less `lo` compared unsigned with `hi - lo`
 * (geng-lang m3-bytes-access.md §BA19). */
static GENG_UNUSED int32_t geng_prim_bytes_span_within(void *b, int32_t lo, int32_t hi, int32_t from, int32_t stop) {
    const geng_bytes *bytes = (const geng_bytes *) b;
    int32_t end = stop < bytes->length ? stop : bytes->length;
    int32_t i = from < 0 ? 0 : from;
    if (i >= end) return from;
    if (lo < 0) lo = 0;
    if (hi > 255) hi = 255;
    if (lo > hi) return i;
    const uint8_t *d = bytes->data;
    const uint8_t base = (uint8_t) lo, width = (uint8_t) (hi - lo);
#if defined(__SSE2__)
    {
        const __m128i vbase = _mm_set1_epi8((char) base), vwidth = _mm_set1_epi8((char) width);
        while (end - i >= 16) {
            __m128i x = _mm_sub_epi8(_mm_loadu_si128((const __m128i *) (d + i)), vbase);
            int in = _mm_movemask_epi8(_mm_cmpeq_epi8(_mm_min_epu8(x, vwidth), x));
            if (in != 0xFFFF) return i + __builtin_ctz((unsigned) ~in & 0xFFFFu);
            i += 16;
        }
    }
#elif defined(__ARM_NEON)
    {
        const uint8x16_t vbase = vdupq_n_u8(base), vwidth = vdupq_n_u8(width);
        while (end - i >= 16) {
            uint8x16_t in = vcleq_u8(vsubq_u8(vld1q_u8(d + i), vbase), vwidth);
            if (vminvq_u8(in) != 0xFF) break;
            i += 16;
        }
    }
#endif
    while (i < end && (uint8_t) (d[i] - base) <= width) i++;
    return i;
}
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

/* D1018: an `Array UInt8`'s bytes, one copy. The type says its items are one
 * byte each (`GENG_ELEMENT(I1, ...)`), whatever form the array is in
 * (geng-lang m4-puritty.md §VA47). */
static inline void *geng_prim_bytes_from_array(void *a) {
    int32_t n = ((geng_array *) a)->length;
    geng_bytes *it = geng_bytes_new(n);
    if (n > 0) memcpy(it->data, GENG_ITEMS(a), (size_t) n);
    return it;
}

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
static inline __attribute__((always_inline)) void *geng_arr_append_mode(void *x, void *y, int mode) {
    geng_array *a = x;
    geng_array *b = y;
    if (a->length == 0 && (mode != GENG_APPEND_U || geng_array_block(b)->form != GENG_ARRAY_BUFFER_OWN)) return b;
    if (b->length == 0) return a;
    if ((int64_t) a->length + b->length > INT32_MAX) geng_crash("Array.append: the result is longer than 2^31 - 1 items");
    int32_t n = a->length + b->length;
    geng_array *like = a->length > 0 ? a : b;
    size_t size = like->size;
    int pointers = like->pointers;
    geng_array *ablock = a->length > 0 ? geng_array_block(a) : NULL;
    geng_array *bblock = geng_array_block(b);
    geng_array_buffer *buf;
    char *data;
    if (ablock && GENG_IS_BUFFER(ablock->form) &&
        GENG_ITEMS(a) + (size_t) a->length * size == GENG_BUFFER_ITEMS(ablock) + (size_t) ((geng_array_buffer *) ablock)->used * size &&
        (int64_t) ((geng_array_buffer *) ablock)->used + b->length <= ablock->length) {
        buf = (geng_array_buffer *) ablock;
        char *at = GENG_BUFFER_ITEMS(buf) + (size_t) buf->used * size;
        memcpy(at, GENG_ITEMS(b), (size_t) b->length * size);
        buf->used += b->length;
        geng_array_written(&buf->a, at, b->length);
        data = GENG_ITEMS(a);
    } else if (mode != GENG_APPEND_U && GENG_IS_BUFFER(bblock->form) &&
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
        buf = pointers ? geng_alloc(bytes, GENG_HEADER_ARRAY) : geng_alloc_atomic(bytes, GENG_HEADER_ARRAY);
        buf->a.length = capacity;
        buf->a.size = (uint16_t) size;
        buf->a.pointers = (uint8_t) pointers;
        buf->a.form = mode == GENG_APPEND_PLAIN ? GENG_ARRAY_BUFFER : GENG_ARRAY_BUFFER_OWN;
        buf->a.data = GENG_BUFFER_ITEMS(buf);
        buf->front = front;
        buf->used = front + n;
        data = GENG_BUFFER_ITEMS(buf) + (size_t) front * size;
        memcpy(data, GENG_ITEMS(a), (size_t) a->length * size);
        memcpy(data + (size_t) a->length * size, GENG_ITEMS(b), (size_t) b->length * size);
    }
    /* Last, and nothing of `a` or `b` read after: either may be the block
     * given back, when it is a block of its own and not a view. */
    if (mode != GENG_APPEND_PLAIN && ablock && ablock != &buf->a && ablock != bblock) geng_u_outgrown_array(ablock);
    if (mode == GENG_APPEND_UU && bblock != &buf->a && bblock != ablock) geng_u_outgrown_array(bblock);
    return geng_array_view_new(&buf->a, data, n, &buf->a);
}

static inline void *geng_prim_arr_append(void *x, void *y) { return geng_arr_append_mode(x, y, GENG_APPEND_PLAIN); }
static inline void *geng_prim_arr_append_u(void *x, void *y) { return geng_arr_append_mode(x, y, GENG_APPEND_U); }
static inline void *geng_prim_arr_append_uu(void *x, void *y) { return geng_arr_append_mode(x, y, GENG_APPEND_UU); }

/* D1059: `geng_prim_str_fresh` for an array of plain elements, the only kind
 * the appends pass copies. */
static inline void *geng_prim_arr_fresh(void *x) {
    geng_array *a = x;
    if (a->length == 0) return x;
    int32_t n = a->length;
    size_t size = a->size;
    int32_t capacity = n < 4 ? 8 : n > INT32_MAX / 2 ? n : n * 2;
    size_t bytes = sizeof(geng_array_buffer) + (size_t) capacity * size;
    geng_array_buffer *buf = a->pointers ? geng_alloc(bytes, GENG_HEADER_ARRAY) : geng_alloc_atomic(bytes, GENG_HEADER_ARRAY);
    buf->a.length = capacity;
    buf->a.size = (uint16_t) size;
    buf->a.pointers = a->pointers;
    buf->a.form = GENG_ARRAY_BUFFER;
    buf->a.data = GENG_BUFFER_ITEMS(buf);
    buf->front = 0;
    buf->used = n;
    char *data = GENG_BUFFER_ITEMS(buf);
    memcpy(data, GENG_ITEMS(a), (size_t) n * size);
    return geng_array_view_new(&buf->a, data, n, &buf->a);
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

/* ---- TransientOp (D236, C7, D976) ------------------------------------------ *
 *
 * JavaScript's `_ArrayPrim_Transient`, transcribed (geng.h). A write stores
 * into the handle's buffer and answers the same handle; the buffer is copied
 * first only when it has no room, holds another shape, is not the handle's
 * to write, or is one of pointers a collection has seen (geng_transient_owns).
 * `tr_new`'s argument is a capacity hint, and a buffer learns its element's
 * size from the first write, since `tr_new` is not told it. */

static inline geng_transient *geng_transient_new(int32_t live, int32_t state, void *link) {
    geng_transient *it = geng_alloc(sizeof *it, GENG_HEADER_LAYOUT(geng_transient_layout));
    it->live = live;
    it->state = (uint16_t) state;
#ifdef GENG_NO_NURSERY
    it->epoch = 0;
#else
    it->epoch = geng_nursery_epoch;
#endif
    it->key = 0;
    it->room = 0;
    it->link = link;
    it->items = (char *) GENG_ITEMS(link);
    return it;
}

static inline void *geng_prim_tr_new(int32_t capacity) {
    return geng_transient_new(0, GENG_TR_MINE, geng_array_alloc(capacity < 0 ? 0 : capacity, 0, 1));
}

/* Dnene5: `tr_new`, where a count below 0 stands for one past 2^31 - 1 and
 * ends the program naming the limit, as `bt_new` does for bytes (geng-lang
 * m4-refine.md §RF41). */
#define GENG_ARRAY_TOO_LONG "Error: Array: the result is longer than 2^31 - 1 elements"
/* A builder holds at most INT32_MAX elements: a push onto a full one, and
 * a run that would pass it, stop here, before `live + 1` overflows. */
#define GENG_BUILDER_TOO_LONG "Array.Builder: a builder of more than 2147483647 elements"
static inline void *geng_prim_tr_new_or_crash(int32_t capacity) {
    if (capacity < 0) geng_crash(GENG_ARRAY_TOO_LONG);
    return geng_prim_tr_new(capacity);
}

static inline void *geng_prim_tr_from_array(void *a) {
    return geng_transient_new(((geng_array *) a)->length, GENG_TR_FROZEN, a);
}

/* A buffer of pointers past this many bytes, a quarter of the nursery's
 * default budget, is written in place though a collection has seen it. */
#define GENG_TR_COPY_SEEN ((size_t) 1 << 20)

/* Whether a write that ends at `end` of items of `size` bytes goes into `t`'s
 * buffer as it is: `t` owns it on this thread, it has room and holds items of
 * the shape, and it holds no pointers, is young, was copied this epoch or is
 * too large to copy once a collection (D975).
 *
 * The test passed is remembered in `t` as a key, the epoch and the shape it
 * passed for, and `room`, the buffer's length then, so that a later write of
 * the shape in the same epoch that ends within the room is one compare of
 * each (m4-puritty.md §VA26, D1000). Nothing else the test reads changes
 * within the epoch: `state`, the owner's number with it, and `link` change
 * only where the key is cleared (`geng_transient_copy`, `tr_to_array`), and
 * a young buffer stays young until the next minor collection, which moves
 * the epoch. A key is never 0, since an item's size is at least 1, so a
 * cleared key matches nothing; the size is at most 16, so the shape fits in
 * the key's low byte.
 * The full test is the slow path, the owner's among it. */
#ifdef GENG_NO_NURSERY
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
    if (t->state != GENG_TR_MINE) return 0;
    geng_array *own = t->link;
    if (own->size != size || own->pointers != pointers || own->length < end) return 0;
#ifdef GENG_NO_NURSERY
    t->key = GENG_TR_KEY(size, pointers);
    t->room = own->length;
    return 1;
#else
    if (!pointers || t->epoch == geng_nursery_epoch || geng_young(own) || (size_t) own->length * size > GENG_TR_COPY_SEEN) {
        t->key = GENG_TR_KEY(size, pointers);
        t->room = own->length;
        return 1;
    }
    return 0;
#endif
}

/* A buffer an owner's write outgrew, given back (geng.c, D1051). */
void geng_tr_outgrown(void *buffer);

/* `t`'s buffer replaced by a copy with room for a write that ends at `end`,
 * doubling when it grows, holding `t`'s items when they are of the shape;
 * `t` then owns it, this epoch. A buffer `t` owned is read by nothing else
 * (D976: no older handle is read; `toArray` freezes the handle it shares a
 * buffer from), so it goes back to Boehm under `geng_tr_drop`'s tests
 * (geng-lang m4-memory-proofs.md §MP4.1, D1051). */
static GENG_UNUSED geng_array *geng_transient_copy(geng_transient *t, int32_t end, size_t size, int pointers) {
    int owned = t->state == GENG_TR_MINE;
    geng_array *old = t->link;
    int32_t capacity = (t->state & 1) == GENG_TR_OWNER && old->length > t->live ? old->length : t->live;
    if (capacity < end) {
        /* Doubled in 64 bits: past 2^30 elements `capacity * 2` overflows. */
        int64_t doubled = (int64_t) capacity * 2;
        if (doubled > INT32_MAX) doubled = INT32_MAX;
        capacity = doubled > end ? (int32_t) doubled : end;
    }
    if (capacity < 4) capacity = 4;
    geng_array *fresh = geng_array_alloc_unset(capacity, size, !pointers);
    old = t->link;
    int32_t keep = old->size != size ? 0 : t->live;
    if (keep > 0) memcpy(GENG_ITEMS(fresh), GENG_ITEMS(old), (size_t) keep * size);
    /* What it does not hold yet a collection must not read as pointers. */
    if (pointers) memset(GENG_ITEMS(fresh) + (size_t) keep * size, 0, (size_t) (capacity - keep) * size);
    t->link = fresh;
    t->items = (char *) GENG_ITEMS(fresh);
    if (owned) geng_tr_outgrown(old);
#ifndef GENG_NO_NURSERY
    /* Remembered whole, not by `&t->link`, so that a collection moves
     * `items` with the buffer (geng.h, D1014). */
    if (geng_young(fresh) && !geng_young(t)) geng_remember_object(t, GENG_HEADER_LAYOUT(geng_transient_layout));
#endif
    t->key = 0;
    t->state = GENG_TR_MINE;
#ifndef GENG_NO_NURSERY
    t->epoch = geng_nursery_epoch;
#endif
    return fresh;
}

/* The buffer a write of items of `size` bytes ending at `end` goes into. */
GENG_TR_INLINE geng_array *geng_transient_writable(geng_transient *t, int32_t end, size_t size, int pointers) {
    if (__builtin_expect(geng_transient_owns(t, end, size, pointers), 1)) return t->link;
    return geng_transient_copy(t, end, size, pointers);
}

/* A write of `count` items at `index`, which is at most `t`'s length, past
 * which the write lengthens it as a push does: the buffer the caller writes
 * them into, `t`'s length moved to cover them. */
static GENG_UNUSED geng_array *geng_transient_run(geng_transient *t, int32_t index, int32_t count, size_t size, int pointers) {
    int64_t reach = (int64_t) index + count;
    if (reach > INT32_MAX) geng_crash(GENG_BUILDER_TOO_LONG);
    int32_t end = (int32_t) reach;
    geng_array *buffer = geng_transient_writable(t, end, size, pointers);
    if (end > t->live) t->live = end;
    return buffer;
}

/* `tr_set_array`'s items, as many as the array holds, at `index` (D904).
 * Its element's size and shape are the array's, as `arr_append`'s are. */
static inline void *geng_prim_tr_set_array(void *transient, int32_t index, void *array) {
    geng_transient *t = transient;
    geng_array *a = array;
    int32_t n = a->length;
    if (n == 0) return t;
    geng_array *buffer = geng_transient_run(t, index, n, a->size, a->pointers);
    char *at = GENG_ITEMS(buffer) + (size_t) index * a->size;
    memmove(at, GENG_ITEMS(a), (size_t) n * a->size);
    geng_array_written(buffer, at, n);
    return t;
}

/* `copyWithin`'s move of `n` items from `from` to `to`, both runs within the
 * length (D904): a `memmove`, which reads before it writes where they
 * overlap. */
static inline void *geng_prim_tr_copy_within(void *transient, int32_t to, int32_t from, int32_t n) {
    geng_transient *t = transient;
    if (n <= 0 || to == from) return t;
    geng_array *old = t->link;
    size_t size = old->size;
    geng_array *buffer = geng_transient_run(t, to, n, size, old->pointers);
    char *items = GENG_ITEMS(buffer);
    memmove(items + (size_t) to * size, items + (size_t) from * size, (size_t) n * size);
    geng_array_written(buffer, items + (size_t) to * size, n);
    return t;
}

/* Items `from + a` to `from + b - 1` reversed in place, a swap at a time. */
static GENG_UNUSED void geng_tr_reverse(char *items, size_t size, int32_t a, int32_t b) {
    char swap[16];
    for (b--; a < b; a++, b--) {
        char *x = items + (size_t) a * size, *y = items + (size_t) b * size;
        memcpy(swap, x, size);
        memcpy(x, y, size);
        memcpy(y, swap, size);
    }
}

/* `rotate`'s turn of the `n` items from `from` by `by` places toward the
 * start, those that pass it coming back in at the end (m4-puritty.md §VA20,
 * D991). The smaller side is held on the C stack while a `memmove` moves the
 * other, or, when neither side fits in 64 bytes, three reversals in place: no
 * allocation either way, so nothing collects while the items are out of the
 * buffer. A side of one 8-byte item, a region's scroll by a line, is held in
 * a word, so the `memmove` is the turn's one call, where two `memcpy`s of a
 * size known only at run time were two more (m4-puritty.md §VA36, D1015).
 * The items are the buffer's own, moved and none added, so a write of them
 * is barriered as `tr_copy_within`'s is. */
static inline void *geng_prim_tr_rotate(void *transient, int32_t from, int32_t n, int32_t by) {
    geng_transient *t = transient;
    if (by <= 0 || by >= n) return t;
    geng_array *old = t->link;
    size_t size = old->size;
    geng_array *buffer = geng_transient_run(t, from, n, size, old->pointers);
    char *run = GENG_ITEMS(buffer) + (size_t) from * size;
    size_t front = (size_t) by * size, back = (size_t) (n - by) * size;
    char held[64];
    if (size == 8 && by == 1) {
        uint64_t word;
        memcpy(&word, run, 8);
        memmove(run, run + 8, back);
        memcpy(run + back, &word, 8);
    } else if (size == 8 && n - by == 1) {
        uint64_t word;
        memcpy(&word, run + front, 8);
        memmove(run + 8, run, front);
        memcpy(run, &word, 8);
    } else if (front <= sizeof held) {
        memcpy(held, run, front);
        memmove(run, run + front, back);
        memcpy(run + back, held, front);
    } else if (back <= sizeof held) {
        memcpy(held, run + front, back);
        memmove(run + back, run, front);
        memcpy(run, held, back);
    } else {
        geng_tr_reverse(run, size, 0, by);
        geng_tr_reverse(run, size, by, n);
        geng_tr_reverse(run, size, 0, n);
    }
    geng_array_written(buffer, run, n);
    return t;
}

/* `appendSlice`'s push of `source`'s items from `from` up to `to` onto `t`
 * (m4-puritty.md §VA24, D996): one `memcpy`, with no array between them.
 * The source's buffer is read once `t`'s is writable, which may have copied
 * it, so that the two being one builder reads what the write goes into; a
 * transient a C local holds is pinned, so `source` itself does not move. The
 * items go in as `tr_set_array`'s do, so a young pointer among them is
 * remembered. */
static inline void *geng_prim_tr_append_slice(void *transient, void *source, int32_t from, int32_t to) {
    geng_transient *t = transient;
    geng_transient *s = source;
    int32_t n = to - from;
    if (n <= 0) return t;
    int32_t index = t->live;
    geng_array *held = s->link;
    size_t size = held->size;
    geng_array *buffer = geng_transient_run(t, index, n, size, held->pointers);
    char *at = GENG_ITEMS(buffer) + (size_t) index * size;
    memcpy(at, GENG_ITEMS((geng_array *) s->link) + (size_t) from * size, (size_t) n * size);
    geng_array_written(buffer, at, n);
    return t;
}

/* `pushUtf8`'s write of a code point's UTF-8 onto a builder of bytes
 * (m3-bytes-access.md §BA21, Dnene32): one test of the handle for one to
 * four bytes, where a push a byte tested it for each. A value that is not a
 * scalar value is U+FFFD's three bytes. */
static GENG_UNUSED void *geng_tr_push_utf8_wide(geng_transient *t, int32_t cp);

/* The ASCII byte inline, as `tr_push_I1` is, and the rest out of line. */
GENG_TR_INLINE void *geng_prim_tr_push_utf8(void *transient, int32_t cp) {
    geng_transient *t = transient;
    if (__builtin_expect((uint32_t) cp < 0x80, 1)) {
        if (__builtin_expect(t->live == INT32_MAX, 0)) geng_crash(GENG_BUILDER_TOO_LONG);
        geng_array *buffer = geng_transient_writable(t, t->live + 1, 1, 0);
        ((uint8_t *) GENG_ITEMS(buffer))[t->live] = (uint8_t) cp;
        t->live++;
        return t;
    }
    return geng_tr_push_utf8_wide(t, cp);
}

static GENG_UNUSED void *geng_tr_push_utf8_wide(geng_transient *t, int32_t cp) {
    uint8_t b[4];
    int32_t n;
    if (cp < 0 || cp > 0x10FFFF || (cp >= 0xD800 && cp <= 0xDFFF)) {
        b[0] = 0xEF, b[1] = 0xBF, b[2] = 0xBD, n = 3;
    } else if (cp < 0x800) {
        b[0] = (uint8_t) (0xC0 | (cp >> 6)), b[1] = (uint8_t) (0x80 | (cp & 0x3F)), n = 2;
    } else if (cp < 0x10000) {
        b[0] = (uint8_t) (0xE0 | (cp >> 12)), b[1] = (uint8_t) (0x80 | ((cp >> 6) & 0x3F));
        b[2] = (uint8_t) (0x80 | (cp & 0x3F)), n = 3;
    } else {
        b[0] = (uint8_t) (0xF0 | (cp >> 18)), b[1] = (uint8_t) (0x80 | ((cp >> 12) & 0x3F));
        b[2] = (uint8_t) (0x80 | ((cp >> 6) & 0x3F)), b[3] = (uint8_t) (0x80 | (cp & 0x3F)), n = 4;
    }
    int32_t index = t->live;
    geng_array *buffer = geng_transient_run(t, index, n, 1, 0);
    memcpy((uint8_t *) GENG_ITEMS(buffer) + index, b, (size_t) n);
    return t;
}

/* `spanMasked` over a builder of `Int64` (Dnene32): the first index from
 * `from`, below `stop` and the length, whose word masked is not `want`;
 * `from` when there is none to look at. It only reads. */
static inline int32_t geng_prim_tr_span_masked(void *transient, int64_t mask, int64_t want, int32_t from, int32_t stop) {
    geng_transient *t = transient;
    int32_t end = stop < t->live ? stop : t->live;
    int32_t i = from < 0 ? 0 : from;
    if (i >= end) return from;
    const int64_t *items = (const int64_t *) t->items;
    while (i < end && (items[i] & mask) == want) i++;
    return i;
}

/* `appendNarrowed`: the low byte of each of `source`'s words from `from` up
 * to `stop`, clamped, pushed onto a builder of bytes in one write (Dnene32).
 * The two are never one builder, their items being of two sizes; the
 * source's buffer is read after the write, which may have collected. */
static inline void *geng_prim_tr_append_narrowed(void *transient, void *source, int32_t from, int32_t stop) {
    geng_transient *t = transient;
    geng_transient *s = source;
    int32_t end = stop < s->live ? stop : s->live;
    int32_t start = from < 0 ? 0 : from;
    int32_t n = end - start;
    if (n <= 0) return t;
    int32_t index = t->live;
    geng_array *buffer = geng_transient_run(t, index, n, 1, 0);
    uint8_t *to = (uint8_t *) GENG_ITEMS(buffer) + index;
    const int64_t *items = (const int64_t *) GENG_ITEMS((geng_array *) s->link) + start;
    for (int32_t k = 0; k < n; k++) to[k] = (uint8_t) items[k];
    return t;
}

static inline int32_t geng_prim_tr_length(void *t) { return ((geng_transient *) t)->live; }

/* Items `from` up to `to` copied into an array, the transient left as it was
 * (m4-puritty.md §VA16): one `memcpy`. The array is young, so a pointer
 * copied into it needs no barrier. */
static inline void *geng_prim_tr_slice(void *transient, int32_t from, int32_t to) {
    geng_transient *t = transient;
    int32_t n = to - from;
    if (n <= 0) n = 0;
    geng_array *buffer = t->link;
    geng_array *it = geng_array_alloc_unset(n, buffer->size, !buffer->pointers);
    buffer = t->link;
    if (n > 0) memcpy(GENG_ITEMS(it), GENG_ITEMS(buffer) + (size_t) from * buffer->size, (size_t) n * buffer->size);
    return it;
}

/* The owner hands its buffer out, which nothing writes after, and is frozen
 * on it; a frozen handle answers a copy. */
static inline void *geng_prim_tr_to_array(void *transient) {
    geng_transient *t = transient;
    if (t->state == GENG_TR_MINE) {
        t->state = GENG_TR_FROZEN;
        t->key = 0;
        geng_array_shrink(t->link, t->live);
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
/* A store of an element into a transient's buffer (D993). A pointer the slot
 * holds already is neither stored nor passed to the barrier: the slot is
 * accounted for, seen by the last collection or remembered when it was
 * written, and `Builder.update` putting a row back where it came from then
 * writes nothing. */
#define GENG_STORE_I1(buffer, slot, v) (*(slot) = (v))
#define GENG_STORE_I2(buffer, slot, v) (*(slot) = (v))
#define GENG_STORE_I4(buffer, slot, v) (*(slot) = (v))
#define GENG_STORE_I8(buffer, slot, v) (*(slot) = (v))
#define GENG_STORE_F4(buffer, slot, v) (*(slot) = (v))
#define GENG_STORE_F8(buffer, slot, v) (*(slot) = (v))
#define GENG_STORE_U(buffer, slot, v) (*(slot) = (v))
#define GENG_STORE_P(buffer, slot, v)                                                                        \
    do {                                                                                                     \
        if (*(slot) != (v)) {                                                                                \
            *(slot) = (v);                                                                                   \
            geng_write_barrier((buffer), (slot), (v));                                                       \
        }                                                                                                    \
    } while (0)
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
    /* `tr_new` at a known element: its buffer of the element's size from the                               \
     * start, so the first write does not copy it (m4-puritty.md §VA16).                                   \
     * Plain `tr_new` is the one for an element no shape is known for. */                                   \
    static inline void *geng_prim_tr_new_##S(int32_t capacity) {                                             \
        return geng_transient_new(0, GENG_TR_MINE, geng_array_alloc(capacity < 0 ? 0 : capacity, sizeof(T), !(POINTERS)));  \
    }                                                                                                        \
    static inline void *geng_prim_tr_new_or_crash_##S(int32_t capacity) {                                    \
        if (capacity < 0) geng_crash(GENG_ARRAY_TOO_LONG);                                                   \
        return geng_prim_tr_new_##S(capacity);                                                               \
    }                                                                                                        \
    GENG_TR_INLINE T geng_prim_tr_get_##S(void *transient, int32_t i) {                                      \
        return ((T *) ((geng_transient *) transient)->items)[i];                                             \
    }                                                                                                        \
    GENG_TR_INLINE void *geng_prim_tr_push_##S(void *transient, T v) {                                       \
        geng_transient *t = transient;                                                                       \
        if (__builtin_expect(t->live == INT32_MAX, 0)) geng_crash(GENG_BUILDER_TOO_LONG);                    \
        geng_array *buffer = geng_transient_writable(t, t->live + 1, sizeof(T), POINTERS);                   \
        T *slot = (T *) GENG_ITEMS(buffer) + t->live;                                                        \
        *slot = v;                                                                                           \
        GENG_BARRIER_##S(buffer, slot, v);                                                                   \
        t->live++;                                                                                           \
        return t;                                                                                            \
    }                                                                                                        \
    GENG_TR_INLINE void *geng_prim_tr_set_##S(void *transient, int32_t i, T v) {                             \
        geng_transient *t = transient;                                                                       \
        geng_array *buffer = geng_transient_writable(t, t->live, sizeof(T), POINTERS);                       \
        /* the items in one load from the handle (D1014); the buffer for the                                 \
         * barrier of a pointer's shape */                                                                   \
        T *slot = (T *) t->items + i;                                                                        \
        (void) buffer;                                                                                       \
        GENG_STORE_##S(buffer, slot, v);                                                                     \
        return t;                                                                                            \
    }                                                                                                        \
    static inline void *geng_prim_tr_fill_##S(void *transient, int32_t i, int32_t n, T v) {                 \
        geng_transient *t = transient;                                                                       \
        if (n <= 0) return t;                                                                                \
        geng_array *buffer = geng_transient_run(t, i, n, sizeof(T), POINTERS);                               \
        T *slot = (T *) GENG_ITEMS(buffer) + i;                                                              \
        for (int32_t k = 0; k < n; k++) slot[k] = v;                                                         \
        geng_array_written(buffer, (char *) slot, n);                                                        \
        return t;                                                                                            \
    }                                                                                                        \
    /* `f` is called through its adapter, and may allocate past a minor                                      \
     * collection: the buffer stays where it is, since this frame points at                                  \
     * it, and each item it is given passes the barrier. The length moves                                    \
     * once all are written, so `f` sees none of the run. */                                                  \
    static inline void *geng_prim_tr_generate_##S(void *transient, int32_t first, int32_t n, void *f,        \
                                                  geng_adapter *adapter) {                                   \
        geng_transient *t = transient;                                                                       \
        if (n <= 0) return t;                                                                                \
        int32_t live = t->live;                                                                              \
        int64_t reach = (int64_t) live + n;                                                                  \
        if (reach > INT32_MAX) geng_crash(GENG_BUILDER_TOO_LONG);                                            \
        geng_array *buffer = geng_transient_writable(t, (int32_t) reach, sizeof(T), POINTERS);               \
        for (int32_t k = 0; k < n; k++) {                                                                    \
            geng_slot arg = geng_slot_I4((int32_t) ((uint32_t) first + (uint32_t) k));                       \
            geng_slot answer = adapter->call(f, &arg);                                                       \
            T v = geng_get_##S(answer);                                                                      \
            (void) answer;                                                                                   \
            T *slot = (T *) GENG_ITEMS(buffer) + live + k;                                                   \
            *slot = v;                                                                                       \
            GENG_BARRIER_##S(buffer, slot, v);                                                               \
        }                                                                                                    \
        t->live = (int32_t) reach;                                                                           \
        return t;                                                                                            \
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
    static inline void *geng_prim_source_new_##S(void) { return geng_source_new(GENG_##S); }           \
    static inline void *geng_prim_source_emit_##S(void *source, T v) {                                    \
        return geng_source_emit_task(source, geng_slot_##S(v));                                            \
    }                                                                                                      \
    static inline void *geng_prim_source_deliver_##S(void *source, T v) {                                 \
        return geng_source_deliver(source, geng_slot_##S(v), geng_slot_I4(GENG_TRUE), geng_slot_I4(GENG_FALSE)); \
    }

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

/* ---- tr_drop (D1026, geng-lang m4-free.md) -------------------------------
 *
 * The value, and then the transient's buffer given back (`geng_tr_drop`,
 * geng.c, says when it is). Only the drop pass makes one, as the value of the
 * binding that reads the transient last; `Print` computes it into a
 * temporary where it is written, as it does a log (`Low.ordered`), so it is
 * never moved before a read. */

void geng_tr_drop(void *transient);

#define GENG_TR_DROP(S, T)                                                       \
    static inline T geng_prim_tr_drop_##S(void *t, T v) {                         \
        geng_tr_drop(t);                                                         \
        return v;                                                                \
    }

GENG_TR_DROP(I1, int8_t)
GENG_TR_DROP(I2, int16_t)
GENG_TR_DROP(I4, int32_t)
GENG_TR_DROP(I8, int64_t)
GENG_TR_DROP(F4, float)
GENG_TR_DROP(F8, double)
GENG_TR_DROP(U, geng_unit)
GENG_TR_DROP(P, void *)

/* ---- Bytes.Owned (D1031, geng-lang m4-owned-pages.md §OP13) ---------------
 *
 * An owned value is a `geng_bytes` whose bytes are a RAW block of their own,
 * exactly its length, which `block` names as a view's does (geng.h): so when
 * the drop pass proves it dead, `geng_bo_drop` (geng.c) gives the block back
 * and empties the struct, as `geng_tr_drop` freezes a builder on an empty
 * array, and a read through it, which the proof rules out, finds no bytes
 * rather than freed memory. None of these makes a `Bytes` view of one:
 * `bo_to_bytes` copies, and `bo_take_first` shortens the value it takes. An
 * empty one holds no block. Each reads `data` after any allocation, since the
 * nursery may move the block that holds it. */

static const uint8_t geng_bo_none[1] = {0};

static inline geng_bytes *geng_bo_new(int32_t length) {
    uint8_t *block = length > 0 ? geng_alloc_atomic((size_t) length, GENG_HEADER_RAW((size_t) length)) : NULL;
    geng_bytes *it = geng_alloc(sizeof *it, GENG_HEADER_BYTES(sizeof *it));
    it->length = length;
    it->pad = 0;
    it->data = block != NULL ? block : (uint8_t *) geng_bo_none;
    it->buffer = NULL;
    it->block = block;
    return it;
}

/* The builder's items are a byte each (`GENG_ELEMENT(I1, ...)`) once it holds
 * any, and it is taken, so its buffer goes back as `tr_drop` gives one back. */
static inline void *geng_prim_bo_from_builder(void *transient) {
    geng_transient *t = transient;
    int32_t n = t->live;
    geng_bytes *it = geng_bo_new(n);
    if (n > 0) {
        geng_array *items = t->link;
        if (items->size != 1) geng_crash("Bytes.Owned.fromBuilder: a builder whose items are not bytes");
        memcpy(it->data, GENG_ITEMS(items), (size_t) n);
    }
    geng_tr_drop(t);
    return it;
}

static inline int32_t geng_prim_bo_length(void *o) { return ((geng_bytes *) o)->length; }
static inline int8_t geng_prim_bo_get_u8(void *o, int32_t i) { return (int8_t) ((geng_bytes *) o)->data[i]; }

/* `from` up to `to` pushed onto the builder, one `memcpy`, as
 * `tr_append_slice` pushes a builder's: no pointers, so no barrier. */
static inline void *geng_prim_bo_append_to(void *transient, void *o, int32_t from, int32_t to) {
    geng_transient *t = transient;
    int32_t n = to - from;
    if (n <= 0) return t;
    int32_t index = t->live;
    geng_array *buffer = geng_transient_run(t, index, n, 1, 0);
    memcpy(GENG_ITEMS(buffer) + index, ((geng_bytes *) o)->data + from, (size_t) n);
    return t;
}

/* In place: the value is taken, so nothing else sees it shorten. The block
 * keeps its size until it is given back. */
static inline void *geng_prim_bo_take_first(void *o, int32_t n) {
    ((geng_bytes *) o)->length = n;
    return o;
}

static inline void *geng_prim_bo_to_bytes(void *o) {
    int32_t n = ((geng_bytes *) o)->length;
    geng_bytes *it = geng_bytes_new(n);
    if (n > 0) memcpy(it->data, ((geng_bytes *) o)->data, (size_t) n);
    return it;
}

void geng_bo_drop(void *owned);

#define GENG_BO_DROP(S, T)                                                       \
    static inline T geng_prim_bo_drop_##S(void *o, T v) {                         \
        geng_bo_drop(o);                                                         \
        return v;                                                                \
    }

GENG_BO_DROP(I1, int8_t)
GENG_BO_DROP(I2, int16_t)
GENG_BO_DROP(I4, int32_t)
GENG_BO_DROP(I8, int64_t)
GENG_BO_DROP(F4, float)
GENG_BO_DROP(F8, double)
GENG_BO_DROP(U, geng_unit)
GENG_BO_DROP(P, void *)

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


/* BIGINT (geng-lang m4-refine-wrap.md Dgmk30). An integer of any size: its
 * sign and its magnitude, an array of 32-bit limbs, least significant first,
 * with no leading zero limb, so zero is no limbs and never negative. One
 * object with no pointer in it, RAW, made once and never written after (a
 * result is normalized before anything else sees it). Every step that
 * multiplies two limbs or carries out of one is done in 64 bits.
 *
 * The arithmetic is the textbook's: schoolbook multiplication, and Knuth's
 * algorithm D (TAOCP 4.3.1) for division, as Hacker's Delight writes it
 * (`divmnu`). `and`, `or` and `xor` read a negative value as two's complement
 * of unbounded width, as JavaScript and Erlang do: each operand is written out
 * in a field one limb wider than either, the operation done limb by limb, and
 * the field read back. `big_shr` floors, as `>>` does there. */
typedef struct geng_big {
    int32_t negative;
    int32_t length;
    uint32_t limbs[];
} geng_big;

static inline geng_big *geng_big_alloc(int64_t length) {
    if (length > 0x3fffffff) geng_crash("out of memory");
    size_t bytes = sizeof(geng_big) + (size_t) length * 4;
    geng_big *b = geng_alloc_atomic(bytes, GENG_HEADER_RAW(bytes));
    b->negative = 0;
    b->length = (int32_t) length;
    return b;
}

/* Drops leading zero limbs, and the sign of zero. Only on an object nothing
 * else has seen yet. */
static inline geng_big *geng_big_norm(geng_big *b) {
    while (b->length > 0 && b->limbs[b->length - 1] == 0) b->length--;
    if (b->length == 0) b->negative = 0;
    return b;
}

static inline int geng_big_mag_cmp(const uint32_t *a, int32_t an, const uint32_t *b, int32_t bn) {
    if (an != bn) return an < bn ? -1 : 1;
    for (int32_t i = an - 1; i >= 0; i--)
        if (a[i] != b[i]) return a[i] < b[i] ? -1 : 1;
    return 0;
}

/* |a| + |b|, with the given sign. */
static inline geng_big *geng_big_mag_add(const geng_big *a, const geng_big *b, int32_t negative) {
    if (a->length < b->length) {
        const geng_big *t = a;
        a = b;
        b = t;
    }
    geng_big *r = geng_big_alloc((int64_t) a->length + 1);
    uint64_t carry = 0;
    for (int32_t i = 0; i < a->length; i++) {
        carry += (uint64_t) a->limbs[i] + (i < b->length ? b->limbs[i] : 0);
        r->limbs[i] = (uint32_t) carry;
        carry >>= 32;
    }
    r->limbs[a->length] = (uint32_t) carry;
    r->negative = negative;
    return geng_big_norm(r);
}

/* |a| - |b| where |a| >= |b|, with the given sign. */
static inline geng_big *geng_big_mag_sub(const geng_big *a, const geng_big *b, int32_t negative) {
    geng_big *r = geng_big_alloc(a->length);
    int64_t borrow = 0;
    for (int32_t i = 0; i < a->length; i++) {
        int64_t d = (int64_t) a->limbs[i] - (i < b->length ? b->limbs[i] : 0) - borrow;
        borrow = d < 0;
        r->limbs[i] = (uint32_t) d;
    }
    r->negative = negative;
    return geng_big_norm(r);
}

/* a + b, with b's sign read as `bneg`: subtraction is addition of the
 * negation without making it. */
static inline geng_big *geng_big_add_signed(const geng_big *a, const geng_big *b, int32_t bneg) {
    if (a->negative == bneg) return geng_big_mag_add(a, b, a->negative);
    if (geng_big_mag_cmp(a->limbs, a->length, b->limbs, b->length) >= 0) return geng_big_mag_sub(a, b, a->negative);
    return geng_big_mag_sub(b, a, bneg);
}

static inline void *geng_prim_big_add(void *a, void *b) {
    return geng_big_add_signed(a, b, ((geng_big *) b)->negative);
}

static inline void *geng_prim_big_sub(void *a, void *b) {
    const geng_big *y = b;
    return geng_big_add_signed(a, b, y->length > 0 && !y->negative);
}

static inline void *geng_prim_big_mul(void *a, void *b) {
    const geng_big *x = a;
    const geng_big *y = b;
    if (x->length == 0 || y->length == 0) return geng_big_alloc(0);
    geng_big *r = geng_big_alloc((int64_t) x->length + y->length);
    memset(r->limbs, 0, (size_t) r->length * 4);
    for (int32_t i = 0; i < x->length; i++) {
        uint64_t carry = 0;
        for (int32_t j = 0; j < y->length; j++) {
            carry += (uint64_t) x->limbs[i] * y->limbs[j] + r->limbs[i + j];
            r->limbs[i + j] = (uint32_t) carry;
            carry >>= 32;
        }
        r->limbs[i + y->length] = (uint32_t) carry;
    }
    r->negative = x->negative != y->negative;
    return geng_big_norm(r);
}

static inline void *geng_prim_big_neg(void *a) {
    const geng_big *x = a;
    geng_big *r = geng_big_alloc(x->length);
    memcpy(r->limbs, x->limbs, (size_t) x->length * 4);
    r->negative = x->length > 0 && !x->negative;
    return r;
}

/* Knuth's algorithm D on magnitudes: `u` of `m` limbs by `v` of `n`, where
 * 2 <= n <= m and v's top limb is not zero. The quotient's m - n + 1 limbs go
 * to `q`, and the remainder's n to `r`. */
static inline void geng_big_divmnu(uint32_t *q, uint32_t *r, const uint32_t *u, const uint32_t *v, int32_t m, int32_t n) {
    const uint64_t b = (uint64_t) 1 << 32;
    int s = __builtin_clz(v[n - 1]);
    geng_big *vt = geng_big_alloc(n);
    geng_big *ut = geng_big_alloc((int64_t) m + 1);
    uint32_t *vn = vt->limbs;
    uint32_t *un = ut->limbs;
    for (int32_t i = n - 1; i > 0; i--) vn[i] = (v[i] << s) | (s ? (uint32_t) ((uint64_t) v[i - 1] >> (32 - s)) : 0);
    vn[0] = v[0] << s;
    un[m] = s ? (uint32_t) ((uint64_t) u[m - 1] >> (32 - s)) : 0;
    for (int32_t i = m - 1; i > 0; i--) un[i] = (u[i] << s) | (s ? (uint32_t) ((uint64_t) u[i - 1] >> (32 - s)) : 0);
    un[0] = u[0] << s;
    for (int32_t j = m - n; j >= 0; j--) {
        uint64_t num = ((uint64_t) un[j + n] << 32) | un[j + n - 1];
        uint64_t qhat = num / vn[n - 1];
        uint64_t rhat = num - qhat * vn[n - 1];
        while (qhat >= b || qhat * vn[n - 2] > ((rhat << 32) | un[j + n - 2])) {
            qhat--;
            rhat += vn[n - 1];
            if (rhat >= b) break;
        }
        int64_t k = 0;
        int64_t t;
        for (int32_t i = 0; i < n; i++) {
            uint64_t p = qhat * vn[i];
            t = (int64_t) un[i + j] - k - (int64_t) (p & 0xffffffffu);
            un[i + j] = (uint32_t) t;
            k = (int64_t) (p >> 32) - (t >> 32);
        }
        t = (int64_t) un[j + n] - k;
        un[j + n] = (uint32_t) t;
        q[j] = (uint32_t) qhat;
        if (t < 0) {
            q[j]--;
            k = 0;
            for (int32_t i = 0; i < n; i++) {
                t = (int64_t) un[i + j] + vn[i] + k;
                un[i + j] = (uint32_t) t;
                k = t >> 32;
            }
            un[j + n] += (uint32_t) k;
        }
    }
    for (int32_t i = 0; i < n; i++) r[i] = (un[i] >> s) | (s ? (uint32_t) ((uint64_t) un[i + 1] << (32 - s)) : 0);
}

/* The truncated quotient (`want_quotient`) or the remainder, which takes the
 * dividend's sign. Precondition: a divisor that is not zero. */
static inline geng_big *geng_big_divide(const geng_big *x, const geng_big *y, int want_quotient) {
    if (geng_big_mag_cmp(x->limbs, x->length, y->limbs, y->length) < 0) {
        if (want_quotient) return geng_big_alloc(0);
        geng_big *r = geng_big_alloc(x->length);
        memcpy(r->limbs, x->limbs, (size_t) x->length * 4);
        r->negative = x->negative;
        return r;
    }
    geng_big *q = geng_big_alloc((int64_t) x->length - y->length + 1);
    geng_big *r = geng_big_alloc(y->length);
    if (y->length == 1) {
        uint64_t rem = 0;
        for (int32_t i = x->length - 1; i >= 0; i--) {
            uint64_t cur = (rem << 32) | x->limbs[i];
            q->limbs[i] = (uint32_t) (cur / y->limbs[0]);
            rem = cur % y->limbs[0];
        }
        r->limbs[0] = (uint32_t) rem;
    } else {
        geng_big_divmnu(q->limbs, r->limbs, x->limbs, y->limbs, x->length, y->length);
    }
    q->negative = x->negative != y->negative;
    r->negative = x->negative;
    return geng_big_norm(want_quotient ? q : r);
}

static inline void *geng_prim_big_quot(void *a, void *b) { return geng_big_divide(a, b, 1); }
static inline void *geng_prim_big_rem(void *a, void *b) { return geng_big_divide(a, b, 0); }

static inline int32_t geng_prim_big_eq(void *a, void *b) {
    const geng_big *x = a;
    const geng_big *y = b;
    return GENG_BOOL(x->negative == y->negative && geng_big_mag_cmp(x->limbs, x->length, y->limbs, y->length) == 0);
}

static inline int32_t geng_prim_big_lt(void *a, void *b) {
    const geng_big *x = a;
    const geng_big *y = b;
    if (x->negative != y->negative) return GENG_BOOL(x->negative);
    int c = geng_big_mag_cmp(x->limbs, x->length, y->limbs, y->length);
    return GENG_BOOL(x->negative ? c > 0 : c < 0);
}

/* Limb `i` of `x` as two's complement of unbounded width: a negative value's
 * limbs are its magnitude's complemented, plus one carried from the bottom,
 * and every limb past its magnitude is all ones. `carry` is the running carry
 * of that plus one. */
static inline uint32_t geng_big_tc_limb(const geng_big *x, int32_t i, uint64_t *carry) {
    uint32_t m = i < x->length ? x->limbs[i] : 0;
    if (!x->negative) return m;
    uint64_t v = (uint64_t) (uint32_t) ~m + *carry;
    *carry = v >> 32;
    return (uint32_t) v;
}

/* 0 `and`, 1 `or`, 2 `xor`. */
static inline geng_big *geng_big_bitwise(const geng_big *x, const geng_big *y, int op) {
    int32_t n = (x->length > y->length ? x->length : y->length) + 1;
    geng_big *r = geng_big_alloc(n);
    uint64_t cx = 1, cy = 1;
    for (int32_t i = 0; i < n; i++) {
        uint32_t a = geng_big_tc_limb(x, i, &cx);
        uint32_t b = geng_big_tc_limb(y, i, &cy);
        r->limbs[i] = op == 0 ? (a & b) : op == 1 ? (a | b) : (a ^ b);
    }
    if (r->limbs[n - 1] >> 31) {
        /* Negative: the magnitude is the field's two's complement. */
        uint64_t carry = 1;
        for (int32_t i = 0; i < n; i++) {
            uint64_t v = (uint64_t) (uint32_t) ~r->limbs[i] + carry;
            r->limbs[i] = (uint32_t) v;
            carry = v >> 32;
        }
        r->negative = 1;
    }
    return geng_big_norm(r);
}

static inline void *geng_prim_big_and(void *a, void *b) { return geng_big_bitwise(a, b, 0); }
static inline void *geng_prim_big_or(void *a, void *b) { return geng_big_bitwise(a, b, 1); }
static inline void *geng_prim_big_xor(void *a, void *b) { return geng_big_bitwise(a, b, 2); }

/* Precondition: a count of 0 or more. */
static inline void *geng_prim_big_shl(void *a, int32_t count) {
    const geng_big *x = a;
    if (x->length == 0) return geng_big_alloc(0);
    int32_t q = count / 32;
    int s = count % 32;
    geng_big *r = geng_big_alloc((int64_t) x->length + q + 1);
    memset(r->limbs, 0, (size_t) r->length * 4);
    for (int32_t i = 0; i < x->length; i++) {
        uint64_t v = (uint64_t) x->limbs[i] << s;
        r->limbs[i + q] |= (uint32_t) v;
        r->limbs[i + q + 1] |= (uint32_t) (v >> 32);
    }
    r->negative = x->negative;
    return geng_big_norm(r);
}

/* Precondition: a count of 0 or more. Floors: a negative value that loses a
 * one bit goes one further from zero. */
static inline void *geng_prim_big_shr(void *a, int32_t count) {
    const geng_big *x = a;
    int32_t q = count / 32;
    int s = count % 32;
    if (q >= x->length) {
        geng_big *r = geng_big_alloc(x->negative ? 1 : 0);
        if (x->negative) {
            r->limbs[0] = 1;
            r->negative = 1;
        }
        return r;
    }
    int lost = 0;
    for (int32_t i = 0; i < q; i++) lost |= x->limbs[i] != 0;
    if (s > 0) lost |= (x->limbs[q] & (((uint32_t) 1 << s) - 1)) != 0;
    int32_t n = x->length - q;
    geng_big *r = geng_big_alloc((int64_t) n + 1);
    for (int32_t i = 0; i < n; i++) {
        uint64_t v = x->limbs[i + q];
        if (i + q + 1 < x->length) v |= (uint64_t) x->limbs[i + q + 1] << 32;
        r->limbs[i] = (uint32_t) (v >> s);
    }
    r->limbs[n] = 0;
    if (x->negative && lost) {
        uint64_t carry = 1;
        for (int32_t i = 0; i <= n && carry; i++) {
            uint64_t v = (uint64_t) r->limbs[i] + carry;
            r->limbs[i] = (uint32_t) v;
            carry = v >> 32;
        }
    }
    r->negative = x->negative;
    return geng_big_norm(r);
}

static inline void *geng_prim_i64_to_big(int64_t n) {
    geng_big *r = geng_big_alloc(2);
    uint64_t m = n < 0 ? (uint64_t) 0 - (uint64_t) n : (uint64_t) n;
    r->limbs[0] = (uint32_t) m;
    r->limbs[1] = (uint32_t) (m >> 32);
    r->negative = n < 0;
    return geng_big_norm(r);
}

static inline void *geng_prim_i32_to_big(int32_t n) { return geng_prim_i64_to_big(n); }

/* The low 64 bits, as two's complement. */
static inline int64_t geng_prim_big_to_i64(void *a) {
    const geng_big *x = a;
    uint64_t m = (x->length > 0 ? x->limbs[0] : 0) | (x->length > 1 ? (uint64_t) x->limbs[1] << 32 : 0);
    if (x->negative) m = (uint64_t) 0 - m;
    return (int64_t) m;
}

/* A literal: decimal digits, a minus sign first when it is negative, which
 * the frontend wrote and the wire checked. Read nine digits at a time. */
static inline void *geng_big_from_decimal(const char *text) {
    int negative = *text == '-';
    if (negative) text++;
    size_t digits = strlen(text);
    geng_big *r = geng_big_alloc((int64_t) (digits / 9 + 2));
    int32_t used = 0;
    while (*text) {
        uint32_t chunk = 0;
        uint32_t scale = 1;
        for (int k = 0; k < 9 && *text; k++, text++) {
            chunk = chunk * 10 + (uint32_t) (*text - '0');
            scale *= 10;
        }
        uint64_t carry = chunk;
        for (int32_t i = 0; i < used; i++) {
            carry += (uint64_t) r->limbs[i] * scale;
            r->limbs[i] = (uint32_t) carry;
            carry >>= 32;
        }
        if (carry) r->limbs[used++] = (uint32_t) carry;
    }
    r->length = used;
    r->negative = negative;
    return geng_big_norm(r);
}

#endif
