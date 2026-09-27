/* geng_alloc behind the X8 seam, three ways. Compiled with one of
 *   -DGENG_ALLOC_BUMP     the spike's own: bump a 64 MiB arena, never free
 *   -DGENG_ALLOC_GC       Boehm GC_malloc (scanned)
 *   -DGENG_ALLOC_ATOMIC   Boehm, and geng_alloc_atomic is GC_malloc_atomic
 * geng_alloc_atomic is the entry a generator would call for a pointer-free
 * object; under BUMP and GC it is geng_alloc.
 */
#define _DEFAULT_SOURCE
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

_Noreturn void geng_crash(const char *message);
static unsigned long long geng_alloc_count, geng_alloc_bytes;

unsigned long long geng_alloc_counter(void) { return geng_alloc_count; }
unsigned long long geng_alloc_byte_counter(void) { return geng_alloc_bytes; }

#if defined(GENG_ALLOC_BUMP)
#include <sys/mman.h>
/* The spike's arena, but reserved with mmap(MAP_NORESERVE) so that its size
 * (GENG_BUMP_BYTES, default the spike's 64 MiB) can exceed what a workload
 * touches; RSS is then exactly the bytes bumped. */
static char *geng_heap;
static size_t geng_used, geng_heap_bytes = 64u * 1024u * 1024u;
void geng_heap_init(void) {
    const char *e = getenv("GENG_BUMP_BYTES");
    if (e) geng_heap_bytes = strtoull(e, NULL, 10);
    geng_heap = mmap(NULL, geng_heap_bytes, PROT_READ | PROT_WRITE,
                     MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    if (geng_heap == MAP_FAILED) geng_crash("out of memory reserving the heap");
}
void *geng_alloc(size_t bytes) {
    size_t aligned = (bytes + 7u) & ~(size_t) 7u;
    if (geng_used + aligned > geng_heap_bytes) geng_crash("heap exhausted");
    void *it = geng_heap + geng_used;
    geng_used += aligned;
    geng_alloc_count++; geng_alloc_bytes += bytes;
    return it;
}
void *geng_alloc_atomic(size_t bytes) { return geng_alloc(bytes); }
#else
#define GC_THREADS
#include <gc.h>
/* Boehm 8.2 starts its parallel markers lazily -- on the first
 * GC_pthread_create or GC_allow_register_threads, or on this call -- so a
 * single-threaded program marks on one core unless it asks. GENG_GC_PAR=1 asks. */
/* GENG_GC_NO_INTERIOR=1: Boehm recognises only pointers to an object's first
 * byte. Its default (all interior pointers) also pads every object by one
 * byte so a pointer one past the end keeps it alive, which puts a 16-byte
 * object in a 32-byte slot. */
void geng_heap_init(void) {
    if (getenv("GENG_GC_NO_INTERIOR")) GC_set_all_interior_pointers(0);
    GC_INIT();
    if (getenv("GENG_GC_PAR")) GC_start_mark_threads();
}
void *geng_alloc(size_t bytes) {
    void *it = GC_MALLOC(bytes);
    if (!it) geng_crash("out of memory");
    geng_alloc_count++; geng_alloc_bytes += bytes;
    return it;
}
void *geng_alloc_atomic(size_t bytes) {
#if defined(GENG_ALLOC_ATOMIC)
    void *it = GC_MALLOC_ATOMIC(bytes);
#else
    void *it = GC_MALLOC(bytes);
#endif
    if (!it) geng_crash("out of memory");
    geng_alloc_count++; geng_alloc_bytes += bytes;
    return it;
}
#endif

__attribute__((destructor)) static void geng_alloc_report(void) {
    if (getenv("GENG_ALLOC_REPORT")) {
#if defined(GENG_ALLOC_BUMP)
        fprintf(stderr, "allocs=%llu bytes=%llu\n", geng_alloc_count, geng_alloc_bytes);
#else
        fprintf(stderr, "allocs=%llu bytes=%llu gc_no=%lu heap=%zu\n", geng_alloc_count,
                geng_alloc_bytes, (unsigned long) GC_get_gc_no(), GC_get_heap_size());
#endif
    }
}
