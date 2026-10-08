/* Two Geng libraries in one process (docs/m3-embed.md §EM8): libprobe and
 * libprobe2, the same program under two prefixes, each called from its own
 * threads at once, allocating, collecting and crashing. */

#include <pthread.h>
#include <stdio.h>

#define EMBED_PREFIX probe
#include "probe.h"
#undef PROBE_H
#undef EMBED_PREFIX
#define EMBED_PREFIX probe2
#include "probe.h"

static int bad[2];

#define WORKER(NAME, P, K)                                                                       \
    static void *NAME(void *arg) {                                                               \
        (void) arg;                                                                              \
        geng_handle kept;                                                                        \
        int32_t v;                                                                               \
        if (P##_build(50000, &kept) != GENG_OK) bad[K]++;                                         \
        for (int i = 0; i < 3000; i++) {                                                         \
            if (P##_add1(i, &v) != GENG_OK || v != i + 1) bad[K]++;                              \
            if (i % 10 == 0 && (P##_churn(20000, &v) != GENG_OK || v != 4096)) bad[K]++;         \
            if (i % 100 == 0 && P##_deepAlloc(100000000, &v) != GENG_CRASH) bad[K]++;            \
            if (P##_lookup(kept, 7, &v) != GENG_OK || v != 14) bad[K]++;                         \
        }                                                                                        \
        return NULL;                                                                             \
    }

WORKER(one, probe, 0)
WORKER(two, probe2, 1)

int main(void) {
    if (probe_init() != GENG_OK || probe2_init() != GENG_OK) return 2;
    pthread_t a[4], b[4];
    for (int i = 0; i < 4; i++) {
        pthread_create(&a[i], NULL, one, NULL);
        pthread_create(&b[i], NULL, two, NULL);
    }
    for (int i = 0; i < 4; i++) {
        pthread_join(a[i], NULL);
        pthread_join(b[i], NULL);
    }
    uint64_t m1, M1, l1, m2, M2, l2;
    probe_stats(&m1, &M1, &l1);
    probe2_stats(&m2, &M2, &l2);
    printf("two libraries: %s, %d and %d bad; minors %llu and %llu, whole collections %llu\n", bad[0] || bad[1] ? "FAIL" : "ok", bad[0], bad[1],
           (unsigned long long) m1, (unsigned long long) m2, (unsigned long long) M1);
    return bad[0] || bad[1] ? 1 : 0;
}
