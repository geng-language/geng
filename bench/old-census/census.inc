/* bench/old-census: what dies old, and where it was made (m4-dies-old.md).
 *
 * `apply.py` includes this at the end of a copy of geng.c and hooks it in:
 *
 *   - `geng_alloc` and `geng_alloc_atomic` are made out of line, so that the
 *     address they return to names the Geng function that allocated (or a
 *     runtime helper, and then the address that helper returns to). A young
 *     object's site is kept in a shadow of the nursery, a 32-bit site number
 *     for each 8 bytes of the reservation.
 *   - every object that enters Boehm is counted by its site and by how it
 *     entered: promoted by a minor collection (the site the shadow kept for
 *     its young address), born old because it is too large for a chunk, an
 *     `ANY` object, or `geng_alloc_old`'s.
 *   - every such object of 256 bytes or more, and one in 16 of the smaller
 *     ones (weighed 16), is followed by a disappearing link to learn which
 *     full collection found it dead, or whether a drop gave it back first
 *     (D1026's `geng_tr_drop`, D1031's `geng_bo_drop`).
 *
 * GENG_OLD_CENSUS=PREFIX writes PREFIX.sites and PREFIX.samples at exit.
 * Built with -fno-omit-frame-pointer, so that a helper's caller can be read.
 * The tables are malloc'ed or mapped, never static: the nursery scans the
 * program's static data as roots (m4-free.md §FR3). */

#include <gc/gc.h>

#define CENSUS_SITES (1u << 18)
typedef struct {
    void *a[6];
    unsigned long long entered[4], count[4];
} census_site;
static census_site *census_sites;
static uint32_t *census_shadow;
static uint32_t census_cur;

typedef struct {
    uint32_t site;
    uint32_t bytes;
    uint8_t cause;
    uint8_t kind;
    uint8_t fate; /* 0 alive at exit, 1 found dead by a collection, 2 dropped */
    uint8_t weight;
    uint32_t gc_birth, gc_death;
    unsigned long long clock_birth, clock_death; /* bytes entered so far */
    uintptr_t at;
} census_sample;

/* In chunks that never move, since Boehm keeps each link's address. */
#define CENSUS_CHUNK ((size_t) 1 << 20)
#define CENSUS_CHUNKS 512
static census_sample *census_chunks[CENSUS_CHUNKS];
static GC_word *census_link_chunks[CENSUS_CHUNKS];
#define SAMPLE(n) census_chunks[(n) / CENSUS_CHUNK][(n) % CENSUS_CHUNK]
#define LINK(n) census_link_chunks[(n) / CENSUS_CHUNK][(n) % CENSUS_CHUNK]
static size_t census_n;
static size_t *census_alive;
static size_t census_alive_n, census_alive_cap;
static unsigned long long census_clock;
static uint64_t census_rng = 0x9e3779b97f4a7c15ull;

/* Tracked address to sample, for the drops: open addressing, linear probing,
 * deletion by backward shift. */
static uintptr_t *census_keys;
static size_t *census_vals;
static size_t census_hcap, census_hn;

static size_t census_hash(uintptr_t k) { return (size_t) ((k >> 4) * 0x9e3779b97f4a7c15ull) & (census_hcap - 1); }

static void census_hput(uintptr_t k, size_t v);
static void census_hgrow(void) {
    uintptr_t *ok = census_keys;
    size_t *ov = census_vals, oc = census_hcap;
    census_hcap = oc ? 2 * oc : 1 << 16;
    census_keys = calloc(census_hcap, sizeof *census_keys);
    census_vals = calloc(census_hcap, sizeof *census_vals);
    census_hn = 0;
    for (size_t i = 0; i < oc; i++)
        if (ok[i]) census_hput(ok[i], ov[i]);
    free(ok);
    free(ov);
}

static void census_hput(uintptr_t k, size_t v) {
    if (2 * (census_hn + 1) > census_hcap) census_hgrow();
    size_t i = census_hash(k);
    while (census_keys[i] && census_keys[i] != k) i = (i + 1) & (census_hcap - 1);
    if (!census_keys[i]) census_hn++;
    census_keys[i] = k;
    census_vals[i] = v;
}

static long census_hfind(uintptr_t k) {
    if (!census_hcap) return -1;
    size_t i = census_hash(k);
    while (census_keys[i]) {
        if (census_keys[i] == k) return (long) i;
        i = (i + 1) & (census_hcap - 1);
    }
    return -1;
}

static void census_hdel(size_t i) {
    census_keys[i] = 0;
    census_hn--;
    size_t j = i;
    for (;;) {
        j = (j + 1) & (census_hcap - 1);
        if (!census_keys[j]) return;
        size_t h = census_hash(census_keys[j]);
        /* Move j back to i when its home is not cyclically in (i, j]. */
        if ((j > i && (h <= i || h > j)) || (j < i && (h <= i && h > j))) {
            census_keys[i] = census_keys[j];
            census_vals[i] = census_vals[j];
            census_keys[j] = 0;
            i = j;
        }
    }
}

/* The addresses the six frames above the caller's return to, by the
 * frame-pointer chain (built with -fno-omit-frame-pointer). */
static __attribute__((noinline)) uint32_t census_site_here(void) {
    if (census_sites == NULL) return 0;
    void *a[6] = {0};
    void **fp = __builtin_frame_address(1);
    for (int i = 0; i < 6 && fp != NULL; i++) {
        a[i] = fp[1];
        void **up = fp[0];
        if (up <= fp || (char *) up - (char *) fp > (1 << 20)) break;
        fp = up;
    }
    uintptr_t k = 0;
    for (int i = 0; i < 6; i++) k = k * 1000003 ^ (uintptr_t) a[i];
    size_t h = (size_t) (k * 0x9e3779b97f4a7c15ull >> 40) & (CENSUS_SITES - 1);
    while (census_sites[h].a[0] != NULL && memcmp(census_sites[h].a, a, sizeof a) != 0) h = (h + 1) & (CENSUS_SITES - 1);
    if (census_sites[h].a[0] == NULL) memcpy(census_sites[h].a, a, sizeof a);
    return (uint32_t) h + 1;
}

static GC_on_collection_event_proc census_before;

static void census_event(GC_EventType e) {
    if (census_before) census_before(e);
    if (e != GC_EVENT_END) return;
    size_t kept = 0;
    for (size_t i = 0; i < census_alive_n; i++) {
        size_t n = census_alive[i];
        census_sample *s = &SAMPLE(n);
        if (s->fate != 0) continue;
        if (LINK(n) == 0) {
            s->fate = 1;
            s->gc_death = (uint32_t) GC_get_gc_no();
            s->clock_death = census_clock;
            /* Out of the address table before Boehm hands the block out
             * again. */
            long h = census_hfind(s->at);
            if (h >= 0 && census_vals[h] == n) census_hdel((size_t) h);
        } else {
            census_alive[kept++] = n;
        }
    }
    census_alive_n = kept;
}

static void census_entered(void *it, size_t bytes, geng_header header, int cause, uint32_t site) {
    if (census_sites == NULL) return;
    census_clock += bytes;
    if (site) {
        census_sites[site - 1].entered[cause] += bytes;
        census_sites[site - 1].count[cause]++;
    }
    int weight = 1;
    if (bytes < 256) {
        census_rng ^= census_rng << 13;
        census_rng ^= census_rng >> 7;
        census_rng ^= census_rng << 17;
        if ((census_rng & 15) != 0) return;
        weight = 16;
    }
    if (census_n >= CENSUS_CHUNK * CENSUS_CHUNKS) return;
    size_t n = census_n++;
    if (census_chunks[n / CENSUS_CHUNK] == NULL) {
        census_chunks[n / CENSUS_CHUNK] = calloc(CENSUS_CHUNK, sizeof(census_sample));
        census_link_chunks[n / CENSUS_CHUNK] = GC_MALLOC_ATOMIC_UNCOLLECTABLE(CENSUS_CHUNK * sizeof(GC_word));
    }
    SAMPLE(n) = (census_sample) {site, (uint32_t) bytes, (uint8_t) cause, (uint8_t) GENG_HEADER_KIND(header), 0, (uint8_t) weight,
                                         (uint32_t) GC_get_gc_no(), 0, census_clock, 0, (uintptr_t) it};
    LINK(n) = GC_HIDE_POINTER(it);
    GC_general_register_disappearing_link((void **) &LINK(n), it);
    if (census_alive_n == census_alive_cap) {
        census_alive_cap = census_alive_cap ? 2 * census_alive_cap : 1 << 16;
        census_alive = realloc(census_alive, census_alive_cap * sizeof *census_alive);
    }
    census_alive[census_alive_n++] = n;
    census_hput((uintptr_t) it, n);
}

static void census_promoted(void *young, void *copy, size_t bytes, geng_header header) {
    uint32_t site = census_shadow ? census_shadow[((uintptr_t) young - geng_nursery_base) >> 3] : 0;
    census_entered(copy, bytes, header, 0, site);
}

static void census_freed(void *block) {
    long i = census_hfind((uintptr_t) block);
    if (i < 0) return;
    size_t n = census_vals[i];
    SAMPLE(n).fate = 2;
    SAMPLE(n).gc_death = (uint32_t) GC_get_gc_no();
    SAMPLE(n).clock_death = census_clock;
    GC_unregister_disappearing_link((void **) &LINK(n));
    census_hdel((size_t) i);
}

static void census_write(void) {
    const char *prefix = getenv("GENG_OLD_CENSUS");
    char path[4096];
    snprintf(path, sizeof path, "%s.sites", prefix);
    FILE *out = fopen(path, "w");
    if (out == NULL) return;
    fprintf(out, "geng_alloc %p\ngc_no %lu\nminors %llu\nclock %llu\n", (void *) geng_alloc, (unsigned long) GC_get_gc_no(), N.minors, census_clock);
    for (size_t h = 0; h < CENSUS_SITES; h++) {
        census_site *s = &census_sites[h];
        if (s->a[0] == NULL) continue;
        fprintf(out, "%zu", h + 1);
        for (int i = 0; i < 6; i++) fprintf(out, " %p", s->a[i]);
        for (int c = 0; c < 4; c++) fprintf(out, " %llu %llu", s->entered[c], s->count[c]);
        fputc('\n', out);
    }
    fclose(out);
    snprintf(path, sizeof path, "%s.samples", prefix);
    out = fopen(path, "wb");
    if (out == NULL) return;
    for (size_t n = 0; n < census_n; n++) fwrite(&SAMPLE(n), sizeof(census_sample), 1, out);
    fclose(out);
}

static void census_start(void) {
    if (getenv("GENG_OLD_CENSUS") == NULL) return;
    census_sites = calloc(CENSUS_SITES, sizeof *census_sites);
    census_shadow = mmap(NULL, RESERVE / 2, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    if (census_shadow == MAP_FAILED) geng_crash("census: no shadow");
    census_before = GC_get_on_collection_event();
    GC_set_on_collection_event(census_event);
    atexit(census_write);
}

__attribute__((noinline)) void *geng_alloc(size_t bytes, geng_header header) {
    if (census_sites == NULL) return geng_alloc_inner(bytes, header, 0);
    uint32_t site = census_site_here();
    census_cur = site;
    void *it = geng_alloc_inner(bytes, header, 0);
    if (geng_young(it)) census_shadow[((uintptr_t) it - geng_nursery_base) >> 3] = site;
    census_cur = 0;
    return it;
}

__attribute__((noinline)) void *geng_alloc_atomic(size_t bytes, geng_header header) {
    if (census_sites == NULL) return geng_alloc_inner(bytes, header, 1);
    uint32_t site = census_site_here();
    census_cur = site;
    void *it = geng_alloc_inner(bytes, header, 1);
    if (geng_young(it)) census_shadow[((uintptr_t) it - geng_nursery_base) >> 3] = site;
    census_cur = 0;
    return it;
}
