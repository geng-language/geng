/* The threaded collector internal/c-backend/boehm carries, built for Windows
 * (m4-windows.md §WN4.3, D1073): four threads and the main one each build a
 * list of 500,000 cells 20 times, while one list per thread stays live across
 * every collection and is summed again at the end. The world must stop on
 * every thread, the marker threads must run, and a live list must survive;
 * a thread the collector did not know about would lose its list's cells.
 * The same source builds on Linux, with pthreads, for the comparison. */
#define GC_THREADS
#include <gc.h>
#include <stdint.h>
#include <stdio.h>
#ifdef _WIN32
# include <windows.h>
#else
# include <pthread.h>
#endif

typedef struct cell { struct cell *next; long long v; } cell;
enum { THREADS = 4, CELLS = 500000, ROUNDS = 20 };

static cell *build(long long n, long long base) {
    cell *h = NULL;
    for (long long i = 0; i < n; i++) { cell *c = GC_MALLOC(sizeof *c); c->next = h; c->v = base + i; h = c; }
    return h;
}

static long long sum(const cell *c) { long long s = 0; for (; c; c = c->next) s += c->v; return s; }

static long long work(long long id) {
    cell *kept = build(CELLS, id * 1000000);
    long long before = sum(kept), junk = 0;
    for (int r = 0; r < ROUNDS; r++) junk += sum(build(CELLS, r));
    return sum(kept) == before ? junk : -1;
}

#ifdef _WIN32
static DWORD WINAPI run(void *p) { return work((long long) (intptr_t) p) < 0; }
#else
static void *run(void *p) { return (void *) (intptr_t) (work((long long) (intptr_t) p) < 0); }
#endif

int main(void) {
    GC_INIT();
    int bad = 0;
#ifdef _WIN32
    HANDLE t[THREADS];
    for (int i = 0; i < THREADS; i++) t[i] = CreateThread(NULL, 0, run, (void *) (intptr_t) (i + 1), 0, NULL);
#else
    pthread_t t[THREADS];
    for (int i = 0; i < THREADS; i++) pthread_create(&t[i], NULL, run, (void *) (intptr_t) (i + 1));
#endif
    long long mine = work(0);
    if (mine < 0) bad++;
    for (int i = 0; i < THREADS; i++) {
#ifdef _WIN32
        DWORD rc; WaitForSingleObject(t[i], INFINITE); GetExitCodeThread(t[i], &rc); bad += (int) rc;
#else
        void *rc; pthread_join(t[i], &rc); bad += (int) (intptr_t) rc;
#endif
    }
    printf("lost %d of %d kept lists; markers %d; collections %lu; heap %lu MB\n", bad, THREADS + 1,
           GC_get_parallel() ? 1 : 0, (unsigned long) GC_get_gc_no(), (unsigned long) (GC_get_heap_size() >> 20));
    return bad != 0;
}
