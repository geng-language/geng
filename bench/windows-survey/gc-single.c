/* The single-threaded collector (§WN4.3), a library's: a list of 2e6 cells,
 * dropped and rebuilt 20 times. The collector must reclaim, or the heap grows
 * without bound. */
#include <gc.h>
#include <stdio.h>
typedef struct cell { struct cell *next; long long v; } cell;
int main(void) {
    GC_INIT();
    long long sum = 0;
    for (int r = 0; r < 20; r++) {
        cell *h = NULL;
        for (long long i = 0; i < 2000000; i++) { cell *c = GC_MALLOC(sizeof *c); c->next = h; c->v = i; h = c; }
        for (cell *c = h; c; c = c->next) sum += c->v;
    }
    printf("sum %lld collections %lu heap %lu MB\n", sum, (unsigned long) GC_get_gc_no(), (unsigned long) (GC_get_heap_size() >> 20));
    return 0;
}
