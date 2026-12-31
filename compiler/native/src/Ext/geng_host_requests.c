/* The source `Terminal.BackendWorker` puts its requests in, held from a static
 * by an object of the old generation (`geng_alloc_old`). It asks nothing of
 * the system, so every platform has this one. */

#include "geng.h"

typedef struct kept {
    void *source;
} kept;

static kept *requests;

geng_cancel geng_host_keepRequests(void *source, geng_wait *wait) {
    kept *k = geng_alloc_old(sizeof *k, GENG_HEADER_WORDS(kept) | GENG_HEADER_POINTER(kept, source));
    k->source = source;
    geng_write_barrier(k, &k->source, source);
    requests = k;
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}

geng_cancel geng_host_requests(geng_wait *wait) {
    if (requests == NULL) geng_crash("geng: a request was made before anything served one");
    geng_succeed(wait, geng_slot_P(requests->source));
    return (geng_cancel) {0};
}
