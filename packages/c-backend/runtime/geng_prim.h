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

/* A9's bits. A NaN reads as the one quiet pattern, as it does on the BEAM,
 * whose `nan` carries none: Geng has one NaN (A1), and the sign and payload
 * an x86 operation leaves on one are the machine's, not the value's. */

static inline int64_t geng_prim_f64_bits(double a) {
    uint64_t bits;
    if (isnan(a)) return (int64_t) UINT64_C(0x7FF8000000000000);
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
    if (isnan(a)) return (int32_t) UINT32_C(0x7FC00000);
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

#endif
