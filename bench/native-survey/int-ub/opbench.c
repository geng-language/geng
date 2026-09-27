/* The price of the guards the arithmetic table needs in C, at -O2.
 * Every variant runs the same loop over the same 16M operand pairs
 * (numerators random, divisors random in [-64, 64] minus 0 so the raw variant
 * does not trap, 1/129 of them -1; shift counts random in [0, 40)), best of 7.
 *
 *   div raw        a / b                       (UB at minInt / -1; traps)
 *   div prim       b == -1 ? wrap(-a) : a / b  (the spike kernel's i32_div)
 *   div total      b == 0 ? 0 : prim           (A3 in front of it, as Basics does)
 *   rem ...        likewise with %
 *   shl raw        (uint)a << (c & 31)         (JS's masking; not Geng's rule)
 *   shl clamp      c >= 32 ? 0 : (uint)a << c  (A4's clamp over the prim)
 *   sar clamp      c >= 32 ? (a < 0 ? -1 : 0) : a >> c
 *   add inline     the spike kernel's i32_add, static inline
 *   add call       the same function out of line in another TU (-fno-lto),
 *                  which is how the spike links it today
 */
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

#ifndef T
#define T int32_t
#define U uint32_t
#define W 32
#endif

static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec * 1e-9; }
#define N (16 << 20)
static T as[N], bs[N];
static int32_t cs[N];

static inline T prim_div(T a, T b) { if (b == -1) return (T) ((U) 0 - (U) a); return a / b; }
static inline T prim_rem(T a, T b) { if (b == -1) return 0; return a % b; }
static inline T total_div(T a, T b) { return b == 0 ? 0 : prim_div(a, b); }
static inline T total_rem(T a, T b) { return b == 0 ? a : prim_rem(a, b); }
T ext_add(T a, T b); /* opbench_ext.c */
static inline T inl_add(T a, T b) { return (T) ((U) a + (U) b); }

#define BENCH(name, expr) do { \
    double best = 1e9; U acc = 0; \
    for (int r = 0; r < 7; r++) { \
        double t0 = now(); U s = 0; \
        for (int i = 0; i < N; i++) { T a = as[i]; T b = bs[i]; int32_t c = cs[i]; (void) b; (void) c; s += (U) (expr); } \
        double t = now() - t0; if (t < best) best = t; acc = s; \
    } \
    printf("  %-10s %6.2f ns/op  (check %llu)\n", name, best * 1e9 / N, (unsigned long long) acc); \
} while (0)

int main(void) {
    srand(1);
    for (int i = 0; i < N; i++) {
        as[i] = (T) (((uint64_t) rand() << 33) ^ ((uint64_t) rand() << 2) ^ (uint64_t) rand());
        int d = rand() % 129 - 64; if (d == 0) d = 1;
        bs[i] = (T) d;
        cs[i] = rand() % 40;
    }
    printf("width %d\n", W);
    BENCH("div raw", a / b);
    BENCH("div prim", prim_div(a, b));
    BENCH("div total", total_div(a, b));
    BENCH("rem raw", a % b);
    BENCH("rem prim", prim_rem(a, b));
    BENCH("rem total", total_rem(a, b));
    BENCH("shl mask", (T) ((U) a << (c & (W - 1))));
    BENCH("shl clamp", c >= W ? 0 : (T) ((U) a << c));
    BENCH("sar mask", a >> (c & (W - 1)));
    BENCH("sar clamp", c >= W ? (a < 0 ? -1 : 0) : a >> c);
    BENCH("add inline", inl_add(a, b));
    BENCH("add call", ext_add(a, b));
    return 0;
}
