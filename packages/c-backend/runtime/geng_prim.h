/* The primitives (C13), `static inline` (D490). docs/m3-native.md §NA21.
 *
 * §NA16's fifth step writes the table, group by group; what is here is what
 * the spike's seven programs call, which is what the spike's kernel had.
 *
 * Wrapping arithmetic is done in the unsigned type and converted back (D490),
 * and division and remainder carry A3's guards: a zero divisor answers 0 and
 * the dividend, and MIN / -1 wraps to MIN. A comparison answers `Bool`'s tag,
 * GENG_TRUE or GENG_FALSE, which the program defines from `core`'s declaration
 * before it includes this.
 */

#ifndef GENG_PRIM_H
#define GENG_PRIM_H

#include "geng.h"

static inline int32_t geng_prim_i32_add(int32_t a, int32_t b) { return (int32_t) ((uint32_t) a + (uint32_t) b); }
static inline int32_t geng_prim_i32_sub(int32_t a, int32_t b) { return (int32_t) ((uint32_t) a - (uint32_t) b); }
static inline int32_t geng_prim_i32_mul(int32_t a, int32_t b) { return (int32_t) ((uint32_t) a * (uint32_t) b); }
static inline int32_t geng_prim_i32_neg(int32_t a) { return (int32_t) (0u - (uint32_t) a); }

static inline int32_t geng_prim_i32_div(int32_t a, int32_t b) {
    if (b == 0) return 0;
    if (a == INT32_MIN && b == -1) return INT32_MIN;
    return a / b;
}

static inline int32_t geng_prim_i32_rem(int32_t a, int32_t b) {
    if (b == 0) return a;
    if (b == -1) return 0;
    return a % b;
}

static inline int32_t geng_prim_i32_eq(int32_t a, int32_t b) { return a == b ? GENG_TRUE : GENG_FALSE; }
static inline int32_t geng_prim_i32_lt(int32_t a, int32_t b) { return a < b ? GENG_TRUE : GENG_FALSE; }

static inline double geng_prim_f64_add(double a, double b) { return a + b; }
static inline double geng_prim_f64_sub(double a, double b) { return a - b; }
static inline double geng_prim_f64_mul(double a, double b) { return a * b; }
static inline double geng_prim_f64_neg(double a) { return -a; }
static inline double geng_prim_f64_div(double a, double b) { return a / b; }
static inline int32_t geng_prim_f64_eq(double a, double b) { return a == b ? GENG_TRUE : GENG_FALSE; }
static inline int32_t geng_prim_f64_lt(double a, double b) { return a < b ? GENG_TRUE : GENG_FALSE; }

#endif
