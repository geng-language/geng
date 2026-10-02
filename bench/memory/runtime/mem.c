/* bench/memory's runtime variants (docs/m3-memory.md). `run.py` compiles a
 * program's own C again with this file beside a copy of `geng.c` whose
 * `geng_alloc` and `geng_alloc_atomic` are renamed `geng_boehm_alloc` and
 * `geng_boehm_alloc_atomic`, and which calls `geng_mem_before_init` just
 * before `GC_INIT`. One of these is defined:
 *
 *   GENG_MEM_BOEHM   today's runtime, rebuilt the same way: the control.
 *   GENG_MEM_GEN     Boehm's generational mode, with dirty bits the program
 *                    is trusted to report (manual VDB) instead of page
 *                    protection. Nothing reports any: Geng code writes an
 *                    object only while it builds it, and the runtime's
 *                    writes after that are what the survey counts.
 *   GENG_MEM_BUMP    bump.h: an arena never collected, the ceiling.
 *   GENG_MEM_BUMPH   the same with the program's header word (D559) stored
 *                    before every object, as a nursery would store it.
 *   GENG_MEM_CENSUS  Boehm, a collection forced every GENG_MEM_EVERY bytes
 *                    (default 1 MiB), and about one allocation in 1,024
 *                    followed by a disappearing link to learn when it died.
 *
 * GENG_MEM_STATS names a file the totals are written to at exit, and for the
 * census the samples (GENG_MEM_SAMPLES).
 */

#define _GNU_SOURCE
#define GC_THREADS

#include "geng.h"

#include <gc.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>

void *geng_boehm_alloc(size_t bytes, geng_header header);
void *geng_boehm_alloc_atomic(size_t bytes, geng_header header);

static unsigned long long allocated_bytes, allocated_count;
#ifdef GENG_MEM_BUMP
extern char *geng_bump_next;
#endif

static void write_stats(void) {
    const char *file = getenv("GENG_MEM_STATS");
    if (file == NULL) return;
    FILE *out = fopen(file, "w");
    if (out == NULL) return;
    fprintf(out, "allocated_bytes %llu\nallocated_count %llu\n", allocated_bytes, allocated_count);
#ifdef GENG_MEM_BUMP
    extern char *geng_bump_arena(void);
    fprintf(out, "arena_bytes %llu\n", (unsigned long long) (geng_bump_next - geng_bump_arena()));
#else
    struct GC_prof_stats_s s;
    GC_get_prof_stats(&s, sizeof s);
    fprintf(out, "collections %lu\nheap_bytes %lu\nboehm_total_bytes %lu\nfull_gc_ms %lu\n",
            (unsigned long) s.gc_no, (unsigned long) s.heapsize_full,
            (unsigned long) GC_get_total_bytes(), GC_get_full_gc_total_time());
#endif
    fclose(out);
}

#if defined(GENG_MEM_BOEHM) || defined(GENG_MEM_GEN)

void geng_mem_before_init(void) {
#ifdef GENG_MEM_GEN
    GC_set_manual_vdb_allowed(1);
    GC_set_time_limit(GC_TIME_UNLIMITED);
    GC_enable_incremental();
#endif
    GC_start_performance_measurement();
    atexit(write_stats);
}

void *geng_alloc(size_t bytes, geng_header header) {
    allocated_bytes += bytes;
    allocated_count++;
    return geng_boehm_alloc(bytes, header);
}

void *geng_alloc_atomic(size_t bytes, geng_header header) {
    allocated_bytes += bytes;
    allocated_count++;
    return geng_boehm_alloc_atomic(bytes, header);
}

#elif defined(GENG_MEM_BUMP)

char *geng_bump_next;
char *geng_bump_end;
static char *arena;
#define ARENA ((size_t) 48 << 30)

char *geng_bump_arena(void) { return arena; }

void geng_mem_before_init(void) {
    GC_disable();
    atexit(write_stats);
}

void *geng_bump_slow(size_t bytes, uint64_t header) {
    if (arena == NULL) {
        arena = mmap(NULL, ARENA, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
        if (arena == MAP_FAILED) geng_crash("bench/memory: no arena");
        madvise(arena, ARENA, MADV_HUGEPAGE);
        /* GENG_MEM_POPULATE bytes are faulted in here, before the program's
         * own clock starts, so that what it reports is not the kernel
         * zeroing pages a nursery would have reused. */
        const char *populate = getenv("GENG_MEM_POPULATE");
        if (populate != NULL) madvise(arena, strtoull(populate, NULL, 10), MADV_POPULATE_WRITE);
        geng_bump_next = arena;
        geng_bump_end = arena + ARENA;
        return geng_bump(bytes, header);
    }
    geng_crash("bench/memory: the arena is full");
}

/* What `geng.c` and the rows call by name, outside the inline path. */
#undef geng_alloc
#undef geng_alloc_atomic
void *geng_alloc(size_t bytes, geng_header header) { return geng_bump(bytes, header); }
void *geng_alloc_atomic(size_t bytes, geng_header header) { return geng_bump(bytes, header); }


#elif defined(GENG_MEM_CENSUS)

typedef struct {
    unsigned long long birth;
    unsigned long long death;
    uint32_t size;
    uint32_t atomic;
} sample;

#define CHUNK (1 << 20)
#define CHUNKS 256
static sample *samples[CHUNKS];
static GC_word *links[CHUNKS];
static size_t sampled;
static size_t *alive;
static size_t alive_count, alive_capacity;
static unsigned long long every, last_forced, histogram[257], histogram_bytes[257];
static uint64_t rng = 0x9e3779b97f4a7c15ull;
static void write_sites(void);

static void on_event(GC_EventType e) {
    if (e != GC_EVENT_END) return;
    size_t kept = 0;
    for (size_t i = 0; i < alive_count; i++) {
        size_t n = alive[i];
        if (links[n / CHUNK][n % CHUNK] == 0) samples[n / CHUNK][n % CHUNK].death = allocated_bytes;
        else alive[kept++] = n;
    }
    alive_count = kept;
}

static void write_samples(void) {
    const char *file = getenv("GENG_MEM_SAMPLES");
    if (file == NULL) return;
    FILE *out = fopen(file, "wb");
    if (out == NULL) return;
    for (size_t n = 0; n < sampled; n++) fwrite(&samples[n / CHUNK][n % CHUNK], sizeof(sample), 1, out);
    fclose(out);
    const char *h = getenv("GENG_MEM_STATS");
    if (h == NULL) return;
    FILE *stats = fopen(h, "a");
    if (stats == NULL) return;
    for (int i = 0; i <= 256; i++)
        if (histogram[i]) fprintf(stats, "size %d %llu %llu\n", i, histogram[i], histogram_bytes[i]);
    fprintf(stats, "end_bytes %llu\n", allocated_bytes);
    fclose(stats);
}

void geng_mem_before_init(void) {
    const char *e = getenv("GENG_MEM_EVERY");
    every = e ? strtoull(e, NULL, 10) : (1ull << 20);
    GC_set_on_collection_event(on_event);
    GC_start_performance_measurement();
    atexit(write_samples);
    atexit(write_sites);
    atexit(write_stats);
}

/* Where each allocation was made: the address geng_alloc returns to, which
 * is in the Geng function that allocated, since the constructors' helpers
 * are inlined into it, or in geng.c's array and slot helpers. */
#define SITES (1 << 16)
static struct { void *at; unsigned long long count, bytes; } sites[SITES];

static void count_site(void *at, size_t bytes) {
    size_t h = ((uintptr_t) at >> 2) * 0x9e3779b1u % SITES;
    while (sites[h].at != NULL && sites[h].at != at) h = (h + 1) % SITES;
    sites[h].at = at;
    sites[h].count++;
    sites[h].bytes += bytes;
}

static void write_sites(void) {
    const char *file = getenv("GENG_MEM_SITES");
    if (file == NULL) return;
    FILE *out = fopen(file, "w");
    if (out == NULL) return;
    /* The program is position-independent: where geng_alloc is, so that
     * nm's addresses can be moved to these. */
    fprintf(out, "geng_alloc %p\n", (void *) geng_alloc);
    for (size_t h = 0; h < SITES; h++)
        if (sites[h].at != NULL) fprintf(out, "%p %llu %llu\n", sites[h].at, sites[h].count, sites[h].bytes);
    fclose(out);
}

static void *census(void *it, size_t bytes, int atomic, void *at) {
    count_site(at, bytes);
    rng ^= rng << 13;
    rng ^= rng >> 7;
    rng ^= rng << 17;
    if ((rng & 1023) == 0 && sampled < (size_t) CHUNK * CHUNKS) {
        size_t n = sampled++;
        if (samples[n / CHUNK] == NULL) {
            samples[n / CHUNK] = calloc(CHUNK, sizeof(sample));
            links[n / CHUNK] = GC_MALLOC_ATOMIC(CHUNK * sizeof(GC_word));
        }
        samples[n / CHUNK][n % CHUNK] = (sample){allocated_bytes, ~0ull, (uint32_t) bytes, (uint32_t) atomic};
        links[n / CHUNK][n % CHUNK] = GC_HIDE_POINTER(it);
        GC_general_register_disappearing_link((void **) &links[n / CHUNK][n % CHUNK], it);
        if (alive_count == alive_capacity) {
            alive_capacity = alive_capacity ? 2 * alive_capacity : 4096;
            alive = realloc(alive, alive_capacity * sizeof *alive);
        }
        alive[alive_count++] = n;
    }
    histogram[bytes < 256 ? bytes : 256]++;
    histogram_bytes[bytes < 256 ? bytes : 256] += bytes;
    allocated_bytes += bytes;
    allocated_count++;
    if (allocated_bytes - last_forced >= every) {
        last_forced = allocated_bytes;
        GC_gcollect();
    }
    return it;
}

__attribute__((noinline)) void *geng_alloc(size_t bytes, geng_header header) {
    return census(geng_boehm_alloc(bytes, header), bytes, 0, __builtin_return_address(0));
}

__attribute__((noinline)) void *geng_alloc_atomic(size_t bytes, geng_header header) {
    return census(geng_boehm_alloc_atomic(bytes, header), bytes, 1, __builtin_return_address(0));
}

#endif
