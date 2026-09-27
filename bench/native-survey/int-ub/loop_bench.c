/* Times wrap.c's loop_sum (k = 1 and k = 3) over 64M int32s, to price the one
 * place compare.sh finds the wrapping style changing code: an i32 induction
 * variable the compiler may no longer widen or unroll freely. */
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
int64_t loop_sum(const int32_t *xs, int32_t n, int32_t k);
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec * 1e-9; }
int main(void) {
    int32_t n = 64 << 20;
    int32_t *xs = malloc(sizeof *xs * (size_t) n);
    for (int32_t i = 0; i < n; i++) xs[i] = i * 7;
    for (int k = 1; k <= 3; k += 2) {
        double best = 1e9; int64_t s = 0;
        for (int r = 0; r < 7; r++) { double t = now(); s = loop_sum(xs, n, k); t = now() - t; if (t < best) best = t; }
        printf("k=%d sum=%lld best_ms=%.2f\n", k, (long long) s, best * 1e3);
    }
    return 0;
}
