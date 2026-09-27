/* A6's wrapping +, -, *, negate, two ways each, for i32 and i64.
 * STYLE_WRAPV: plain signed C, correct only under -fwrapv.
 * otherwise:   arithmetic in the unsigned type and a conversion back (the spike
 *              kernel's way), correct under any flags.
 * compare.sh builds both and diffs the machine code. */
#include <stdint.h>
#ifdef STYLE_WRAPV
#define BIN(T, U, name, op) T name(T a, T b) { return a op b; }
#define NEG(T, U, name) T name(T a) { return -a; }
#else
#define BIN(T, U, name, op) T name(T a, T b) { return (T) ((U) a op (U) b); }
#define NEG(T, U, name) T name(T a) { return (T) (0u - (U) a); }
#endif
BIN(int32_t, uint32_t, i32_add, +)
BIN(int32_t, uint32_t, i32_sub, -)
BIN(int32_t, uint32_t, i32_mul, *)
NEG(int32_t, uint32_t, i32_neg)
BIN(int64_t, uint64_t, i64_add, +)
BIN(int64_t, uint64_t, i64_sub, -)
BIN(int64_t, uint64_t, i64_mul, *)
NEG(int64_t, uint64_t, i64_neg)

/* Where the style matters: a loop the optimizer can reason about. Under plain
 * signed arithmetic without -fwrapv, `i + 1 > i` is always true and `i * 2 / 2`
 * is `i`. */
int32_t succ_gt(int32_t i) {
#ifdef STYLE_WRAPV
    return i + 1 > i;
#else
    return (int32_t) ((uint32_t) i + 1u) > i;
#endif
}
int32_t twice_half(int32_t i) {
#ifdef STYLE_WRAPV
    return i * 2 / 2;
#else
    return (int32_t) ((uint32_t) i * 2u) / 2;
#endif
}
/* A counted loop over an i32 induction variable (sum 0..n-1 stepping by k),
 * the shape where signed-overflow UB lets the compiler widen to 64 bits. */
int64_t loop_sum(const int32_t *xs, int32_t n, int32_t k) {
    int64_t s = 0;
#ifdef STYLE_WRAPV
    for (int32_t i = 0; i < n; i += k) s += xs[i];
#else
    for (int32_t i = 0; i < n; i = (int32_t) ((uint32_t) i + (uint32_t) k)) s += xs[i];
#endif
    return s;
}
