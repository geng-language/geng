/* Whether a*b+c becomes one fused multiply-add, and whether that changes the
 * answer. Operands come from argv so nothing folds.
 *   direct   a * b + c in one C expression
 *   prims    geng_prim_f64_add(geng_prim_f64_mul(a, b), c), static inline, as
 *            Generate.LowC names the primitives
 *   stmts    t = a * b; r = t + c; in two statements
 * With a = b = 1 + 2^-30 and c = -(1 + 2^-29), the exact product is
 * 1 + 2^-29 + 2^-60; unfused it rounds to 1 + 2^-29 and the sum is 0, fused
 * the sum is 2^-60 = 8.67e-19. */
#include <float.h>
#include <stdio.h>
#include <stdlib.h>
static inline double geng_prim_f64_mul(double a, double b) { return a * b; }
static inline double geng_prim_f64_add(double a, double b) { return a + b; }
__attribute__((noinline)) double direct(double a, double b, double c) { return a * b + c; }
__attribute__((noinline)) double prims(double a, double b, double c) { return geng_prim_f64_add(geng_prim_f64_mul(a, b), c); }
__attribute__((noinline)) double stmts(double a, double b, double c) { double t = a * b; double r = t + c; return r; }
int main(int argc, char **argv) {
    double a = argc > 1 ? strtod(argv[1], NULL) : 1.0000000009313225746154785156250; /* 1 + 2^-30 */
    double c = -(1.0 + 0x1p-29);
    printf("FLT_EVAL_METHOD=%d __FAST_MATH__=%s __FP_FAST_FMA=%s  direct=%g prims=%g stmts=%g\n",
           (int) FLT_EVAL_METHOD,
#ifdef __FAST_MATH__
           "defined",
#else
           "undef",
#endif
#ifdef __FP_FAST_FMA
           "defined",
#else
           "undef",
#endif
           direct(a, a, c), prims(a, a, c), stmts(a, a, c));
    return 0;
}
