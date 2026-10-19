/* The host's side of `bench/sweep/probes/library/math-fns` and
 * `string-numbers`' `fromFloat`, `fromInt` and `toInt` (m3-closeout.md §CL18): the same loops over glibc's libm,
 * `snprintf` and `strtol`, timed in-process, in nanoseconds a call.
 *
 *     cc -O2 -ffp-contract=off -fno-fast-math ref.c -lm -o ref && ./ref N
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static double input(long k) { return (double) (k % 10000) * 0.001; }

static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec * 1e-9;
}

#define LOOP(name, expr)                                          \
    do {                                                          \
        double best = 1e9, acc = 0;                               \
        for (int r = 0; r < 3; r++) {                             \
            double t0 = now();                                    \
            acc = 0;                                              \
            for (long k = n; k > 0; k--) {                        \
                double x = input(k);                              \
                acc += (expr);                                    \
            }                                                     \
            double t = now() - t0;                                \
            if (t < best) best = t;                               \
        }                                                         \
        printf("%-8s %8.2f ns  %ld\n", name, best * 1e9 / n, (long) floor(acc * 1000)); \
    } while (0)

/* The shortest of %.15g, %.16g and %.17g that reads back the same, which is
 * how C programs commonly print a double that round-trips. */
static int shortest(char *out, double x) {
    for (int p = 15; p <= 17; p++) {
        int len = snprintf(out, 32, "%.*g", p, x);
        if (p == 17 || strtod(out, NULL) == x) return len;
    }
    return 0;
}

int main(int argc, char **argv) {
    long n = argc > 1 ? atol(argv[1]) : 16384000;
    LOOP("sqrt", sqrt(x));
    LOOP("log", log(x + 0.001) / log(M_E));
    LOOP("log10", log10(x + 0.001));
    LOOP("sin", sin(x));
    LOOP("cos", cos(x));
    LOOP("tan", tan(x));
    LOOP("asin", asin(x * 0.2 - 1));
    LOOP("acos", acos(x * 0.2 - 1));
    LOOP("atan", atan(x));
    LOOP("atan2", atan2(x, 10 - x));
    LOOP("pow", pow(x + 1, 1.5));

    long m = n / 4;
    char buf[32];
    double best = 1e9;
    long total = 0;
    for (int r = 0; r < 3; r++) {
        double t0 = now();
        total = 0;
        for (long k = 0; k < m; k++) total += shortest(buf, (double) k / 7);
        double t = now() - t0;
        if (t < best) best = t;
    }
    printf("%-8s %8.2f ns  %ld\n", "fromFloat", best * 1e9 / m, total);

    best = 1e9;
    for (int r = 0; r < 3; r++) {
        double t0 = now();
        total = 0;
        for (long k = 0; k < m; k++) total += snprintf(buf, 32, "%ld", k * 487);
        double t = now() - t0;
        if (t < best) best = t;
    }
    printf("%-8s %8.2f ns  %ld\n", "fromInt", best * 1e9 / m, total);

    best = 1e9;
    for (int r = 0; r < 3; r++) {
        double t0 = now();
        total = 0;
        for (long k = 0; k < m; k++) {
            snprintf(buf, 32, "%ld", k);
            total += strtol(buf, NULL, 10);
        }
        double t = now() - t0;
        if (t < best) best = t;
    }
    printf("%-8s %8.2f ns  %ld  (with the snprintf)\n", "toInt", best * 1e9 / m, total);
    return 0;
}
