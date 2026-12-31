/* The runtime's memory, its crash and its entry (docs/m3-native.md §NA24).
 *
 * D488: Boehm behind `geng_alloc` and its atomic twin, marking serial, each
 * handed D559's header word; D561: a nursery in front of it, which Boehm is
 * the old generation of (m3-memory.md §MM12); D521:
 * interior pointers off, with every displacement below 4 KB registered. D520: a free-space divisor of 1, so the
 * heap grows to about twice the live data before it collects, where Boehm's
 * default of 3 collected MapSum 327 times (§NA32.4); GC_FREE_SPACE_DIVISOR in
 * the environment still sets it.
 *
 * D489: the program runs on one thread with a 1 GiB stack, which `main` waits
 * for; a fault in the stack's guard is the stack exhausted, a crash like any
 * other, its message written straight to standard error and exit 1. How the
 * thread is made and the fault is caught is the platform's (`geng_sys.h`,
 * `linux/geng_sys.c`, `windows/geng_sys.c`, m4-windows.md §WN14). §E18's
 * scheduler is `geng_rt.c`, run on the same thread.
 *
 * Built with -DGENG_LIBRARY=name, it is a library's runtime (m3-embed.md
 * §EM16): Boehm single-threaded and the library's own (D616), no program
 * thread, and `geng_embed.c`'s boundary told of every crash, every entry to
 * the slow path and every collection's roots.
 */

#define _GNU_SOURCE
#ifndef GENG_LIBRARY
#define GC_THREADS
#endif

#include "geng.h"
#include "geng_sys.h"

uint64_t geng_owners;

#ifdef GENG_LIBRARY
#include "geng_embed.h"
#ifdef GENG_NO_NURSERY
#error "a library's runtime has the nursery: GENG_NO_NURSERY is a measurement of the executable's"
#endif
/* The runtime's slow path, where both collections start, marked for the
 * boundary (D618), and for `geng_catch` (D764). */
#define SLOW_ENTER() (geng_embed_slow_enter(), slow_depth++)
#define SLOW_LEAVE() (slow_depth--, geng_embed_slow_leave())
#else
#define SLOW_ENTER() slow_enter()
#define SLOW_LEAVE() (slow_depth--)
#endif

#include <gc.h>
#include <gc/gc_inline.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifndef _WIN32
#include <fcntl.h>
#include <unistd.h>
#endif

/* The runtime's own settings from the environment: GENG_GC_PAUSES,
 * GENG_NURSERY and GENG_NURSERY_STATS. A program running with more
 * privilege than whoever set its environment, setuid or setcap, reads none of
 * them (glibc's secure_getenv), since the two report files would otherwise be
 * written as that privilege to any path the caller names (a security review's
 * N4). Windows has no such programs. */
static const char *runtime_env(const char *name) {
#if defined(__GLIBC__)
    const char *value = secure_getenv(name);
#else
    const char *value = getenv(name);
#endif
    /* An empty value is not set, as everywhere in the toolchain (Dnene178). */
    return value != NULL && value[0] != '\0' ? value : NULL;
}

/* A report file, written fresh: a link at the path is not followed, so the
 * file a report lands in is the one named. */
static FILE *open_report(const char *path) {
    if (path == NULL) return NULL;
#ifdef _WIN32
    return fopen(path, "w");
#else
    int fd = open(path, O_WRONLY | O_CREAT | O_TRUNC | O_NOFOLLOW | O_CLOEXEC, 0644);
    if (fd < 0) return NULL;
    FILE *out = fdopen(fd, "w");
    if (out == NULL) close(fd);
    return out;
#endif
}

/* D1026's drops so far (geng-lang m4-free.md): the buffers given back and
 * their bytes, for GENG_NURSERY_STATS; and D1031's, the owned values' blocks
 * (m4-owned-pages.md). */
static unsigned long long dropped_buffers, dropped_bytes, dropped_owned, dropped_owned_bytes;
/* D1051's: the buffers an owner's write outgrew, given back, and their bytes
 * (m4-memory-proofs.md §MP4.1). */
static unsigned long long outgrown_buffers, outgrown_bytes;
static unsigned long long appended_buffers, appended_bytes;

/* ONE ASCII CHARACTER (D779, m3-closeout.md §CL18): a string for each, which
 * `str_slice` and `str_from_codepoints` return for one, as literals are made
 * (geng.h), its count already known. */
#define ONE_BYTE(c) (uint8_t) (c)
#define ONE_BYTE4(c) ONE_BYTE(c), ONE_BYTE(c + 1), ONE_BYTE(c + 2), ONE_BYTE(c + 3)
#define ONE_BYTE16(c) ONE_BYTE4(c), ONE_BYTE4(c + 4), ONE_BYTE4(c + 8), ONE_BYTE4(c + 12)
#define ONE_BYTE64(c) ONE_BYTE16(c), ONE_BYTE16(c + 16), ONE_BYTE16(c + 32), ONE_BYTE16(c + 48)
static uint8_t one_ascii_bytes[128] = {ONE_BYTE64(0), ONE_BYTE64(64)};
#define ONE(c) {1, 2, one_ascii_bytes + (c), NULL, NULL}
#define ONE4(c) ONE(c), ONE(c + 1), ONE(c + 2), ONE(c + 3)
#define ONE16(c) ONE4(c), ONE4(c + 4), ONE4(c + 8), ONE4(c + 12)
#define ONE64(c) ONE16(c), ONE16(c + 16), ONE16(c + 32), ONE16(c + 48)
geng_bytes geng_one_ascii[128] = {ONE64(0), ONE64(64)};

char geng_no_items[16] __attribute__((aligned(16)));

/* CATCHING (D764): the catch `geng_catch` is inside on this thread, if any,
 * and how deep in the runtime's slow path the thread is, where a crash may
 * leave a collection half done and so is never caught. */
static __thread geng_jump *catching;
/* The frame of the `geng_catch` `catching` is in. */
static __thread char *catching_frame;
static __thread int slow_depth;
static _Noreturn void caught(const char *where, const char *message, int length);
#ifndef GENG_LIBRARY
static void slow_enter(void);
/* The crash was the stack exhausted, whose pages below the catch are given
 * back: a gigabyte otherwise stays resident for the rest of the run. */
static __thread int caught_exhausted;
#endif

/* The retention oracle's hooks (m3-remset.md §RS16): nothing unless built
 * with -DGENG_ORACLE and bench/memory/oracle on the include path. */
#if defined(GENG_ORACLE) && !defined(GENG_NO_NURSERY)
static void oracle_old(void *it, geng_header h, int atomic);
static void oracle_freed(void *it, int site);
static void oracle_start(void);
static void oracle_tick(void);
static void oracle_minor(int in);
static void oracle_stack_read(const char *from);
#define ORACLE(x) x
#else
#define ORACLE(x) ((void) 0)
#endif

/* MEMORY
 *
 * Every allocation is handed its header word (geng.h, D559). Boehm's objects
 * do not keep it: stored, it cost 10-60% natively, since it moves a 32-byte
 * `Dict` node into Boehm's 48-byte class (m3-memory.md §MM11). The nursery
 * stores it for its own objects, and an object it promotes into Boehm is
 * copied without it (D560).
 *
 * Built with -DGENG_GC_STRESS=N, the nursery is collected before every N/4th
 * allocation and the whole heap after every fourth of those, so an object
 * only an unrecognised pointer holds is freed or moved and its memory given
 * to a later allocation, which run.py's geng-c-gc holds the corpus to at
 * N = 1000 (D521, D561). The same build allocates Boehm's objects by their
 * headers: Boehm's typed allocation, with the header's map as its
 * descriptor, so the collector scans only the words the header says are
 * pointers. A header that leaves one out has its object's referent freed, or
 * left behind in the nursery, under the corpus; one that names a word that is
 * not a pointer is the emitted C's shape, which only a `P` member is.
 * Elsewhere Boehm scans every object conservatively, which finds a superset
 * of what the typed scan does. */

#ifdef GENG_GC_STRESS
#include <gc/gc_typed.h>

/* A LAYOUT table's descriptor, made once per table, since Boehm's descriptors
 * for maps longer than a word are a finite resource. */
static struct {
    const uint32_t *table;
    GC_descr descr;
} layouts[256];

static GC_descr descr_of(const uint32_t *table, GC_word *map, size_t words) {
    size_t at = ((uintptr_t) table >> 3) % 256;
    for (size_t n = 0; n < 256; n++, at = (at + 1) % 256) {
        if (layouts[at].table == table) return layouts[at].descr;
        if (layouts[at].table == NULL) {
            layouts[at].table = table;
            layouts[at].descr = GC_make_descriptor(map, words);
            return layouts[at].descr;
        }
    }
    geng_crash("geng-c-gc: more than 256 LAYOUT tables");
}

static void *geng_typed(size_t bytes, geng_header header, int atomic) {
    size_t words = (bytes + sizeof(GC_word) - 1) / sizeof(GC_word);
    GC_word map[(words + GC_WORDSZ - 1) / GC_WORDSZ];
    memset(map, 0, sizeof map);
    const uint32_t *table = NULL;
    switch (GENG_HEADER_KIND(header)) {
    case GENG_KIND_WORDS:
        for (int i = 0; i < GENG_HEADER_MAP; i++)
            if (header >> (16 + i) & 1) GC_set_bit(map, i);
        break;
    case GENG_KIND_BYTES:
        GC_set_bit(map, 1);
        GC_set_bit(map, 2);
        GC_set_bit(map, 3);
        break;
    case GENG_KIND_LAYOUT:
        table = (const uint32_t *) (uintptr_t) (header & ~(geng_header) 7);
        /* A slot's word is named whatever its shape: Boehm is told it may be
         * a pointer, which an integer read as one only keeps alive. */
        for (uint32_t i = 0; i < table[1]; i++) GC_set_bit(map, (table[2 + i] & ~(uint32_t) 7) / 8);
        break;
    case GENG_KIND_RAW:
        return GC_MALLOC_ATOMIC(bytes);
    default:
        /* ARRAY and ANY: every word. */
        return atomic ? GC_MALLOC_ATOMIC(bytes) : GC_MALLOC(bytes);
    }
    GC_descr descr = table ? descr_of(table, map, words) : GC_make_descriptor(map, words);
    return GC_malloc_explicitly_typed(words * sizeof(GC_word), descr);
}

#define GENG_MALLOC(bytes, header) geng_typed((bytes), (header), 0)
#define GENG_MALLOC_ATOMIC(bytes, header) geng_typed((bytes), (header), 1)
#else
#define GENG_MALLOC(bytes, header) ((void) (header), GC_MALLOC(bytes))
#define GENG_MALLOC_ATOMIC(bytes, header) ((void) (header), GC_MALLOC_ATOMIC(bytes))
#endif

/* An object in Boehm, the old generation. */
static void *old_alloc(size_t bytes, geng_header header, int atomic) {
    /* An empty exact array, the only array this small, allocated old (when
     * pinned objects fill the nursery, or there is none) is given a word
     * past its end, so that its `data` points into itself and not at the
     * next object (geng-lang Dnene150, m3-remset.md §RS17). Here and not in
     * `geng_array_alloc_unset`, where even an unlikely test changed what the
     * hot path leaves on the stack, and the minors pinned more. A young
     * one's end is the nursery's, which Boehm does not read as its own, and
     * `forward` points a copy's at `geng_no_items`. */
    if (GENG_HEADER_KIND(header) == GENG_KIND_ARRAY && bytes == sizeof(geng_array)) bytes += sizeof(void *);
    SLOW_ENTER();
    void *it = atomic || GENG_HEADER_KIND(header) == GENG_KIND_RAW ? GENG_MALLOC_ATOMIC(bytes, header) : GENG_MALLOC(bytes, header);
    SLOW_LEAVE();
    if (it == NULL) geng_crash("out of memory");
    ORACLE(oracle_old(it, header, atomic));
    return it;
}

#ifdef GENG_NO_NURSERY

#ifdef GENG_GC_STRESS
static unsigned long geng_allocations;
#define GENG_STRESS() do { if (++geng_allocations % (GENG_GC_STRESS) == 0) GC_gcollect(); } while (0)
#else
#define GENG_STRESS() ((void) 0)
#endif

void *geng_alloc(size_t bytes, geng_header header) {
    GENG_STRESS();
    return old_alloc(bytes, header, 0);
}

void *geng_alloc_atomic(size_t bytes, geng_header header) {
    GENG_STRESS();
    return old_alloc(bytes, header, 1);
}

void geng_array_shrink(geng_array *array, int32_t length) { array->length = length; }

void *geng_alloc_old(size_t bytes, geng_header header) { return old_alloc(bytes, header, 0); }

static void nursery_start(void) {}
static void nursery_thread(char *stack_high) { (void) stack_high; }

#else

/* THE NURSERY (D561, m3-memory.md §MM12)
 *
 * A reservation of RESERVE bytes cut into chunks of CHUNK bytes. A cycle
 * allocates by bumping a pointer through free chunks, one at a time, until it
 * has taken its budget of them (BUDGET bytes, 4 MiB unless the application
 * or GENG_NURSERY says otherwise), or until as many bytes have been allocated
 * old (D592), and then a minor collection runs:
 *
 *   1. Every word of the program thread's stack and registers, of the
 *      program's own static data, and of every live `ANY` object (a row's
 *      outside the tree, D565), is a possible pointer. One into a chunk in use pins the object it falls in,
 *      which a walk of the chunk's headers finds: the object stays where it
 *      is, and is a root.
 *   2. From the pinned objects, the slots the barrier remembered and the old
 *      objects remembered last time, every young object reached is copied into
 *      Boehm without its header, by its header, and its old place made a
 *      forwarding header; the copies are scanned in turn (Cheney's order).
 *   3. An old object left pointing at a pinned one is remembered for the next
 *      collection, weakly: a full collection that finds it dead drops it,
 *      since a pinned object can stay pinned for the whole run (a top-level
 *      parser, a local a long fold reads after it), and an old copy of an
 *      array that held it would otherwise live as long (D766,
 *      m3-remset.md). It is listed under each pinned object it points at,
 *      and read again only by a collection that does not pin one of them:
 *      until then a pinned object has not moved, and reading it would
 *      change nothing, where a deep walk keeps hundreds of thousands of them
 *      pointing at a few pinned objects (Dnene197, m4-self-host.md §SH30).
 *      A chunk holding a pinned object is kept, everything
 *      else in it made a filler; every other chunk is free.
 *
 * Objects are laid end to end in a chunk, header first, and never cross into
 * the next one, so a chunk is walkable from its start, which is what step 1
 * needs. What is too large for a chunk, and every `ANY` object, whose words
 * no header describes, is allocated old. An `ANY` object is never moved, so
 * what it points at in the nursery is pinned (step 1); one allocated large
 * with pointers is scanned at the next collection, by which time it is built.
 * Boehm sees the objects in the chunks in use, not their fillers nor what
 * is past the bump pointer (Dnene149), and the lists here but the weak ones,
 * as roots. A top-level value's static slot (`GENG_CAF`) is a precise root, and
 * not one of the words of step 1 (D767).
 *
 * A collection that frees no chunk because pinned objects fill them is not
 * starved: the budget is of free chunks, and more of the reservation is
 * taken. A collection scans the whole stack and every pinned object, so
 * the budget is at least as large as the roots it scanned last and the
 * objects it pinned, which keeps a deep recursion from making every
 * collection the depth of the stack (D735, m3-scaling.md §SG11). One that
 * frees none because pinned objects fill the whole reservation leaves the
 * nursery full: everything is allocated old, and a collection runs after a
 * budget's worth of it, as D592's does, until one frees a chunk (D643). */

#include <gc/gc_mark.h>

#ifndef GENG_CHUNK
#define GENG_CHUNK (32 << 10)
#endif
#define CHUNK ((size_t) (GENG_CHUNK))
/* The reservation, 512 MiB. A test may make it small, so that a deep
 * recursion's pinned objects fill it quickly (harness/native's
 * full-reservation, D643). */
#ifndef GENG_RESERVE
#define GENG_RESERVE ((size_t) 512 << 20)
#endif
#define RESERVE ((size_t) (GENG_RESERVE))
#define CHUNKS (RESERVE / CHUNK)
/* The budget a program starts with unless GENG_NURSERY says otherwise: an
 * application's `nursery-mib`, which its build passes as GENG_NURSERY_DEFAULT
 * in bytes, or 4 MiB (Dnene198, m4-self-host.md §SH34). */
#ifdef GENG_NURSERY_DEFAULT
#define BUDGET ((size_t) (GENG_NURSERY_DEFAULT))
#else
#define BUDGET ((size_t) 4 << 20)
#endif
/* The longest string promoted with its bytes in itself (D612). 64 measured
 * no better than 32 on the sweep's probes (m3-sweep.md §SW21), and a buffer
 * shared by several strings is copied once for each, which this bounds. */
#define GENG_INLINE_STRING 32
/* The largest view promoted as an exact array of its own when its block is
 * young, as D612 promotes a short string (D703, m3-pushlast.md §PL13.1). */
#define GENG_INLINE_ARRAY 64

enum { CHUNK_FREE, CHUNK_USED, CHUNK_PINNED };

char *geng_nursery_next;
char *geng_nursery_limit;
uintptr_t geng_nursery_base;
uintptr_t geng_nursery_span;
uint16_t geng_nursery_epoch;
#ifdef GENG_GC_STRESS
unsigned long geng_stress_countdown = (GENG_GC_STRESS) / 4;
static unsigned long stress_events;
#endif

/* A growable array of T, in malloc's memory, which Boehm does not scan. */
#define VECTOR(T) \
    struct {      \
        T *items; \
        size_t count, capacity; \
    }
#define PUSH(v, x)                                                                        \
    do {                                                                                  \
        if ((v).count == (v).capacity) {                                                  \
            (v).capacity = (v).capacity ? 2 * (v).capacity : 1024;                        \
            (v).items = realloc((v).items, (v).capacity * sizeof *(v).items);             \
            if ((v).items == NULL) geng_crash("out of memory");                           \
        }                                                                                 \
        (v).items[(v).count++] = (x);                                                     \
    } while (0)

typedef struct {
    void *object;
    geng_header header;
} old_object;

typedef struct {
    void *object;
    void **slot;
} old_slot;

/* An old array's slot remembered weakly (D766): `cell` names a disappearing
 * link to the array, in malloc's memory, which Boehm clears when a full collection finds
 * the object dead, so that the lists keep nothing alive; a slot is its offset
 * in the object, tagged as the barrier tags a `geng_slot`. */
typedef struct {
    uint32_t cell;
    uint32_t at;
} weak_slot;

/* An old object still pointing at a pinned one after a collection, weakly
 * (D766): `link` is a disappearing link to it, cleared as a cell is. It is
 * listed under each pinned object it points at, its targets, and read again
 * only by a collection that does not pin one of them, which moves it; while
 * they stay pinned, reading it would change nothing (Dnene197, m4-self-host.md
 * §SH30). `read` is the collection that last read it, or WEAK_FREE. */
typedef struct {
    void *link;
    geng_header header;
    uint64_t read;
} weak_entry;

#define WEAK_FREE UINT64_MAX

typedef struct {
    char *target;
    VECTOR(uint32_t) entries;
} weak_target;

typedef struct {
    char *target;
    uint32_t entry;
} weak_listing;

#define CELL_CHUNK 4096

static struct {
    uint8_t *state;
    /* Whether a chunk holds an object pinned by this collection. */
    uint8_t *pins;
    /* A bit for each word of the reservation a candidate points at, and the
     * chunks with one, each once. */
    uint64_t *marks;
    uint8_t *marked;
    VECTOR(uint32_t) touched;
    /* The free chunks, the lowest last, so that they are taken in order. */
    uint32_t *free;
    size_t free_count;
    /* Chunks [0, active) have been used; the rest of the reservation not. */
    size_t active;
    size_t budget, taken, least;
    char *stack_high;
    VECTOR(uintptr_t) statics;
    VECTOR(char *) pinned;
    /* What the barrier remembered, with the next collection's twin, kept for
     * what still points at a pinned object; and old objects to scan whole,
     * allocated old since the last collection. */
    VECTOR(old_slot) slots, slots_next;
    VECTOR(old_object) remembered;
    VECTOR(old_object) copied;
    /* An old array's slots still pointing at a pinned object after a
     * collection, weakly, with the next collection's twin (D766). */
    VECTOR(weak_slot) weak_slots, weak_slots_next;
    /* The weak objects (Dnene197): the entries, in chunks of CELL_CHUNK never
     * moved, since Boehm holds their links' addresses; the pinned objects
     * they point at, each with the entries under it, and an index of those
     * by address, open, each slot a target's place plus one; the young
     * objects the scan of an old one found, which it is listed under; and
     * the entries read again that are listed again. */
    weak_entry **weak;
    size_t weak_used, weak_chunks, weak_live;
    VECTOR(uint32_t) weak_free;
    VECTOR(weak_target) targets;
    uint32_t *target_index;
    size_t target_slots;
    VECTOR(char *) found;
    VECTOR(weak_listing) relisted;
    /* The links: chunks of CELL_CHUNK never moved, since Boehm holds their
     * addresses. A cell is taken for an object when a collection first
     * remembers it, kept by every collection that carries an entry of it
     * (`cell_minor`), and given back by the first that does not (`held`). */
    void ***cells;
    uint64_t *cell_minor;
    size_t cells_used, cell_chunks;
    VECTOR(uint32_t) cells_free, held, held_next;
    /* Every `ANY` object, each slot a disappearing link Boehm clears when
     * the object is freed. */
    void ***any;
    size_t any_used, any_chunks;
    VECTOR(size_t) any_free;
    /* Bytes allocated old since the last minor collection (D592). */
    size_t old_since_minor;
    /* Pinned objects fill the whole reservation: allocate old, and collect
     * after a budget's worth of it, as D592 does, until a chunk is free. */
    int full;
    /* For GENG_NURSERY_STATS. */
    unsigned long long minors, old_minors, promoted, pinned_total, scanned_roots, large, any_bytes;
    unsigned long long weak_dropped, cells_most, weak_most, weak_read;
    /* Bytes allocated in the nursery's chunks, counted as each closes, and
     * old from the start by the runtime's choice (geng_alloc_old). */
    unsigned long long young_bytes, old_bytes;
} N;

#define ANY_CHUNK 4096

static inline size_t chunk_of(const void *p) { return ((uintptr_t) p - geng_nursery_base) / CHUNK; }
static inline char *chunk_at(size_t c) { return (char *) geng_nursery_base + c * CHUNK; }

/* The bytes past its header an object takes. */
static size_t body_of(geng_header h, const char *object) {
    switch (GENG_HEADER_KIND(h)) {
    case GENG_KIND_WORDS: return GENG_BODY(((h >> 3) & 0x1fff) * 8);
    case GENG_KIND_ARRAY: {
        const geng_array *a = (const geng_array *) object;
        if (a->form == GENG_ARRAY_VIEW) return GENG_BODY(sizeof(geng_array_view));
        if (GENG_IS_BUFFER(a->form)) return GENG_BODY(sizeof(geng_array_buffer) + (size_t) a->length * a->size);
        return GENG_BODY(sizeof(geng_array) + (size_t) a->length * a->size);
    }
    case GENG_KIND_LAYOUT: return GENG_BODY(((const uint32_t *) (uintptr_t) (h & ~(geng_header) 7))[0]);
    case GENG_KIND_FILLER: return (size_t) (h >> 3);
    case GENG_KIND_FORWARDED: return *(const uint64_t *) object;
    default: return GENG_BODY(h >> 3);
    }
}

static void fill(char *from, char *to) {
    *(geng_header *) from = ((geng_header) (to - from - 8) << 3) | GENG_KIND_FILLER;
#ifdef GENG_GC_STRESS
    /* Dead space poisoned as a free chunk is: a pointer into the nursery
     * that is to no object, which check_object refuses and a program reads
     * as garbage, so that a live object a minor took for dead shows at once,
     * not when its chunk is next reused (m3-remset.md §RS16). */
    for (uintptr_t *w = (uintptr_t *) (from + 8); (char *) (w + 1) <= to; w++) *w = geng_nursery_base + 4;
#endif
}

/* `ANY` OBJECTS */

static void any_register(void *object) {
    size_t i = N.any_free.count ? N.any_free.items[--N.any_free.count] : N.any_used++;
    if (i / ANY_CHUNK >= N.any_chunks) {
        N.any = realloc(N.any, (N.any_chunks + 1) * sizeof *N.any);
        if (N.any == NULL || (N.any[N.any_chunks] = calloc(ANY_CHUNK, sizeof(void *))) == NULL) geng_crash("out of memory");
        N.any_chunks++;
    }
    void **slot = &N.any[i / ANY_CHUNK][i % ANY_CHUNK];
    /* Plainly: malloc's memory is not scanned, so this keeps nothing. */
    *slot = object;
    if (GC_general_register_disappearing_link(slot, object) == GC_NO_MEMORY) geng_crash("out of memory");
}

/* WEAK ENTRIES (D766) */

static inline void **cell_at(uint32_t i) { return &N.cells[i / CELL_CHUNK][i % CELL_CHUNK]; }

/* The object a collection is reading through a weak entry or scanning off
 * `copied`, a root while it does, in this file's statics, which Boehm scans:
 * a full collection the copy `forward` makes may start (copy_alloc), and the
 * object may be reachable only from one the lists no longer keep. */
static void *volatile reading;

static void cell_keep(uint32_t i) {
    if (N.cell_minor[i] == N.minors) return;
    N.cell_minor[i] = N.minors;
    PUSH(N.held_next, i);
}

static uint32_t cell_take(void *object) {
#ifdef GENG_GC_STRESS
    if (GC_base(object) != object) geng_crash("the nursery: a remembered object that is not Boehm's");
#endif
    uint32_t i;
    if (N.cells_free.count) {
        i = N.cells_free.items[--N.cells_free.count];
    } else {
        if (N.cells_used >= UINT32_MAX) geng_crash("the nursery: too many remembered objects");
        i = (uint32_t) N.cells_used++;
        if (i / CELL_CHUNK >= N.cell_chunks) {
            N.cells = realloc(N.cells, (N.cell_chunks + 1) * sizeof *N.cells);
            N.cell_minor = realloc(N.cell_minor, (N.cell_chunks + 1) * CELL_CHUNK * sizeof *N.cell_minor);
            if (N.cells == NULL || N.cell_minor == NULL || (N.cells[N.cell_chunks] = calloc(CELL_CHUNK, sizeof(void *))) == NULL)
                geng_crash("out of memory");
            N.cell_chunks++;
        }
        if (N.cells_used > N.cells_most) N.cells_most = N.cells_used;
    }
    void **cell = cell_at(i);
    /* Plainly: malloc's memory is not scanned, so this keeps nothing. */
    *cell = object;
    if (GC_general_register_disappearing_link(cell, object) == GC_NO_MEMORY) geng_crash("out of memory");
    N.cell_minor[i] = 0;
    cell_keep(i);
    return i;
}

/* The cells no entry was carried past in this collection, given back; one
 * Boehm cleared has no link left to take away. */
static void cells_release(void) {
    for (size_t k = 0; k < N.held.count; k++) {
        uint32_t i = N.held.items[k];
        if (N.cell_minor[i] == N.minors) continue;
        void **cell = cell_at(i);
        if (*cell != NULL) GC_unregister_disappearing_link(cell);
        *cell = NULL;
        PUSH(N.cells_free, i);
    }
    __typeof__(N.held) t = N.held;
    N.held = N.held_next;
    N.held_next = t;
    N.held_next.count = 0;
}

static inline weak_entry *weak_at(uint32_t i) { return &N.weak[i / CELL_CHUNK][i % CELL_CHUNK]; }

static size_t target_hash(const char *target) {
    return (size_t) ((((uintptr_t) target >> 3) * 0x9E3779B97F4A7C15ull) >> 32) & (N.target_slots - 1);
}

/* The index made again for the targets there are, at most half full. */
static void targets_index(void) {
    size_t slots = 64;
    while (slots < 2 * N.targets.count + 2) slots *= 2;
    if (slots > N.target_slots || 4 * slots < N.target_slots) {
        free(N.target_index);
        N.target_index = malloc(slots * sizeof *N.target_index);
        if (N.target_index == NULL) geng_crash("out of memory");
        N.target_slots = slots;
    }
    memset(N.target_index, 0, N.target_slots * sizeof *N.target_index);
    for (size_t i = 0; i < N.targets.count; i++) {
        size_t h = target_hash(N.targets.items[i].target);
        while (N.target_index[h] != 0) h = (h + 1) & (N.target_slots - 1);
        N.target_index[h] = (uint32_t) (i + 1);
    }
}

/* `entry` listed under `target`, a pinned object. An entry listed twice
 * under one is read once a collection all the same (`read`). */
static void target_list(char *target, uint32_t entry) {
    if (N.target_slots == 0) targets_index();
    size_t h = target_hash(target);
    for (uint32_t i; (i = N.target_index[h]) != 0; h = (h + 1) & (N.target_slots - 1)) {
        if (N.targets.items[i - 1].target == target) {
            PUSH(N.targets.items[i - 1].entries, entry);
            return;
        }
    }
    if (N.targets.count >= UINT32_MAX - 1) geng_crash("the nursery: too many remembered objects");
    weak_target fresh = {target, {NULL, 0, 0}};
    PUSH(fresh.entries, entry);
    PUSH(N.targets, fresh);
    if (2 * N.targets.count + 2 > N.target_slots) targets_index();
    else N.target_index[h] = (uint32_t) N.targets.count;
}

static void weak_drop(uint32_t i) {
    weak_entry *e = weak_at(i);
    if (e->link != NULL) GC_unregister_disappearing_link(&e->link);
    e->link = NULL;
    e->read = WEAK_FREE;
    PUSH(N.weak_free, i);
    N.weak_live--;
}

/* ALLOCATING */

static void minor(void);

/* A FULL COLLECTION AFTER A MINOR (geng-lang Dnene151, m3-remset.md §RS19).
 * Every object in a chunk in use is Boehm's root until a minor collection,
 * the dead ones too (D592), and so is every list of old objects the nursery
 * keeps; at a full collection they had kept 62% of what Boehm marked across
 * the corpus, where the oracle's trace reached the rest (§RS18). So a full
 * collection runs after a minor, when what Boehm reads of the nursery is
 * what the minor pinned:
 *
 *   - no full collection starts inside a minor: Boehm is disabled for its
 *     length, and where it must grow meanwhile it grows by a sixteenth of the
 *     heap, not by the whole heap its divisor of 1 (D520) would take;
 *   - when a minor ends, it collects if Boehm's room before its own test
 *     makes one due (`geng_gc_room`) is less than that minor promoted: a
 *     collection that would fall due in the next minor is run now, a minor
 *     early, rather than at its end, past its trigger by what it promoted;
 *   - an allocation made old that makes one due runs a minor first, if the
 *     nursery holds an eighth of what Boehm holds; with less, a minor costs
 *     its roots' scan for little, and Boehm collects as it allocates. */
extern size_t geng_gc_room(void);

/* What Boehm holds: its heap less its free blocks, both kept as counts. */
static size_t boehm_in_use(void) { return GC_get_heap_size() - GC_get_free_bytes(); }
#define DURING_MINOR_DIVISOR 16
#define EARLY_MINOR_SHARE 8
static unsigned long long fulls_after_minor, early_minors;

static int take_chunk(void) {
    if (N.taken >= N.budget || N.free_count == 0) return 0;
    size_t c = N.free[--N.free_count];
    N.state[c] = CHUNK_USED;
    N.taken++;
    geng_nursery_next = chunk_at(c);
    geng_nursery_limit = geng_nursery_next + CHUNK;
    return 1;
}

static void close_chunk(void) {
    if (geng_nursery_next != NULL) N.young_bytes += (unsigned long long) (geng_nursery_next - (geng_nursery_limit - CHUNK));
    if (geng_nursery_next != NULL && geng_nursery_next < geng_nursery_limit) fill(geng_nursery_next, geng_nursery_limit);
    geng_nursery_next = geng_nursery_limit = NULL;
}

/* What does not go in the nursery: old from the start, and scanned at the
 * next collection when it may hold pointers, since it is built after this. */
static void *old_object_alloc(size_t bytes, geng_header header, int atomic) {
    if (geng_nursery_span != 0 && N.taken * CHUNK * EARLY_MINOR_SHARE >= boehm_in_use() && geng_gc_room() < bytes) {
        early_minors++;
        minor();
    }
    if (GENG_HEADER_KIND(header) == GENG_KIND_ANY) {
        void *it = old_alloc(bytes, header, 0);
        N.any_bytes += bytes;
        any_register(it);
        return it;
    }
    void *it = old_alloc(bytes, header, atomic);
    N.large += bytes;
    if (!atomic && GENG_HEADER_KIND(header) != GENG_KIND_RAW) PUSH(N.remembered, ((old_object) {it, header}));
    return it;
}

static void *alloc_slow(size_t bytes, geng_header header, int atomic);

void *geng_alloc_slow(size_t bytes, geng_header header, int atomic) {
    SLOW_ENTER();
    void *it = alloc_slow(bytes, header, atomic);
    SLOW_LEAVE();
    return it;
}

static void *alloc_slow(size_t bytes, geng_header header, int atomic) {
    ORACLE(oracle_tick());
#ifdef GENG_GC_STRESS
    if (geng_stress_countdown == 0) {
        geng_stress_countdown = (GENG_GC_STRESS) / 4;
        if (geng_nursery_span) minor();
        if (++stress_events % 4 == 0) GC_gcollect();
    }
#endif
    size_t take = GENG_BODY(bytes) + 8;
    if (GENG_HEADER_KIND(header) == GENG_KIND_ANY || take > CHUNK || geng_nursery_span == 0 || N.full) {
        /* What is allocated old counts toward the budget too (D592,
         * m3-array.md §AR13). The chunks in use are Boehm's roots until a minor
         * collection, so an old object a dead young one points at lives until
         * then, and a loop whose young allocation is small, a record for each
         * step of a fold, would keep every large block it made: each of
         * 10,000 copies of a growing array, which Boehm then counts as live
         * and sizes its heap by. */
        if (geng_nursery_span != 0 && (N.old_since_minor += bytes) > N.budget * CHUNK) {
            N.old_minors++;
            minor();
        }
        return old_object_alloc(bytes, header, atomic);
    }
    for (int collected = 0;;) {
        char *it = geng_nursery_next;
        if (it != NULL && take <= (size_t) (geng_nursery_limit - it)) {
            geng_nursery_next = it + take;
            *(geng_header *) it = header;
            return it + 8;
        }
        close_chunk();
        if (take_chunk()) continue;
        /* Pinned objects fill the whole reservation. */
        if (collected) {
            N.full = 1;
            N.old_since_minor += bytes;
            return old_object_alloc(bytes, header, atomic);
        }
        minor();
        collected = 1;
    }
}

/* Old from the start, by the runtime's choice (geng.h); scanned at the next
 * collection, as a large object is, since it is written after this. */
void *geng_alloc_old(size_t bytes, geng_header header) {
    if (geng_nursery_span != 0 && N.taken * CHUNK * EARLY_MINOR_SHARE >= boehm_in_use() && geng_gc_room() < bytes) {
        early_minors++;
        minor();
    }
    void *it = old_alloc(bytes, header, 0);
    N.old_bytes += bytes;
    if (GENG_HEADER_KIND(header) == GENG_KIND_ANY) any_register(it);
    else if (GENG_HEADER_KIND(header) != GENG_KIND_RAW) PUSH(N.remembered, ((old_object) {it, header}));
    return it;
}

void geng_remember(void *object, void *slot) { PUSH(N.slots, ((old_slot) {object, slot})); }

/* An old object scanned whole at the next collection, as a large one is: for
 * a field the barrier's slot would forward alone, as a transient's `link`,
 * whose `items` moves with it (D1014). */
void geng_remember_object(void *object, geng_header header) { PUSH(N.remembered, ((old_object) {object, header})); }

void geng_array_shrink(geng_array *array, int32_t length) {
    if (geng_young(array)) {
        char *object = (char *) array;
        size_t before = body_of(GENG_HEADER_ARRAY, object);
        array->length = length;
        size_t after = body_of(GENG_HEADER_ARRAY, object);
        if (before > after) fill(object + after, object + before);
    } else {
        array->length = length;
    }
}

/* PINNING */

static inline void consider(uintptr_t word) {
    if (word - geng_nursery_base >= geng_nursery_span) return;
    size_t k = chunk_of((void *) word);
    if (N.state[k] == CHUNK_FREE) return;
    size_t w = (word - geng_nursery_base) >> 3;
    N.marks[w >> 6] |= (uint64_t) 1 << (w & 63);
    if (!N.marked[k]) {
        N.marked[k] = 1;
        PUSH(N.touched, (uint32_t) k);
    }
}

static void consider_range(const void *low, const void *high) {
    const uintptr_t *p = (const uintptr_t *) (((uintptr_t) low + 7) & ~(uintptr_t) 7);
    for (; (const void *) (p + 1) <= high; p++) consider(*p);
    N.scanned_roots += (uintptr_t) high - (uintptr_t) low;
}

static int by_chunk(const void *a, const void *b) {
    uint32_t x = *(const uint32_t *) a, y = *(const uint32_t *) b;
    return x < y ? -1 : x > y;
}

/* Whether a bit is set for a word in [from, to), offsets into the nursery. */
static int marked_between(uintptr_t from, uintptr_t to) {
    size_t a = from >> 3, b = to >> 3;
    if (a >= b) return 0;
    size_t wa = a >> 6, wb = (b - 1) >> 6;
    uint64_t lo = ~(uint64_t) 0 << (a & 63), hi = ~(uint64_t) 0 >> (63 - ((b - 1) & 63));
    if (wa == wb) return (N.marks[wa] & lo & hi) != 0;
    if (N.marks[wa] & lo) return 1;
    for (size_t i = wa + 1; i < wb; i++)
        if (N.marks[i]) return 1;
    return (N.marks[wb] & hi) != 0;
}

/* Every chunk with a candidate in it walked once, to its last marked word,
 * and each object one falls in, its header included, pinned, in address
 * order, which `pinned` and `neutralize` rely on. A filler is no object.
 * Sorting the chunks and not the candidates, and walking a kept chunk past
 * one filler for each run of dead objects, keeps a deep recursion's pins
 * from costing their depth at every collection (D733, m3-scaling.md §SG11). */
static void pin_candidates(void) {
    if (N.touched.count > 1) qsort(N.touched.items, N.touched.count, sizeof *N.touched.items, by_chunk);
    const size_t words = CHUNK / 8 / 64;
    for (size_t t = 0; t < N.touched.count; t++) {
        size_t k = N.touched.items[t];
        N.marked[k] = 0;
        uint64_t *m = N.marks + k * words;
        size_t last = words;
        while (last > 0 && m[last - 1] == 0) last--;
        uintptr_t base = geng_nursery_base;
        char *at = chunk_at(k), *end = at + CHUNK;
        /* One past the last marked word. */
        char *stop = at + ((last - 1) * 64 + 64 - __builtin_clzll(m[last - 1])) * 8;
        while (at < stop) {
            geng_header h = *(geng_header *) at;
            char *next = at + 8 + body_of(h, at + 8);
            if (next > end) geng_crash("the nursery: a chunk's objects overran it");
            if (GENG_HEADER_KIND(h) != GENG_KIND_FILLER && GENG_HEADER_KIND(h) != GENG_KIND_FORWARDED &&
                marked_between((uintptr_t) at - base, (uintptr_t) next - base)) {
                PUSH(N.pinned, at + 8);
                N.pins[k] = 1;
            }
            at = next;
        }
        memset(m, 0, words * 8);
    }
    N.touched.count = 0;
}

static int pinned(const char *object) {
    if (!N.pins[chunk_of(object)]) return 0;
    size_t low = 0, high = N.pinned.count;
    while (low < high) {
        size_t mid = (low + high) / 2;
        if (N.pinned.items[mid] < object) low = mid + 1;
        else high = mid;
    }
    return low < N.pinned.count && N.pinned.items[low] == object;
}

/* COPYING */

#ifdef GENG_GC_STRESS
/* That a pointer the collector is about to follow is to an object's start in
 * a chunk in use: a header naming a word that is not a pointer, or a pointer
 * a program left uninitialised, which the stress build fills free chunks
 * with one that is not, is caught here. */
/* What a minor collection is scanning, for the message. */
static geng_header scanning;
static const char *scanning_from;

static void check_object(const char *p) {
    if (((uintptr_t) p & 7) != 0 || N.state[chunk_of(p)] == CHUNK_FREE) {
        fflush(stdout);
        fprintf(stderr, "geng-c-gc: a pointer into the nursery that is not to an object, in a %s object whose header is %#llx\n",
                scanning_from ? scanning_from : "root", (unsigned long long) scanning);
        exit(1);
    }
    char *at = chunk_at(chunk_of(p));
    while (at + 8 < p) at += 8 + body_of(*(geng_header *) at, at + 8);
    if (at + 8 != p) geng_crash("geng-c-gc: a pointer into the middle of an object in the nursery");
    if (GENG_HEADER_KIND(*(geng_header *) at) == GENG_KIND_FILLER) geng_crash("geng-c-gc: a pointer to dead space in the nursery, a filler's");
}
#endif

/* A copy's place in Boehm. One that may hold pointers comes from a list of
 * free objects of its size, which Boehm hands over a block at a time
 * (`GC_malloc_many`): allocating each through `GC_malloc` was a sixth of a
 * collection's time. The lists' heads are this file's statics, which Boehm
 * scans, and its objects link through their first words. */
#define LISTS 16
#ifndef GENG_GC_STRESS
static void *lists[LISTS + 1];

/* One with no pointer comes from Boehm's pointer-free objects the same way
 * (D900). Boehm does not read a pointer-free object, so their links would
 * keep only the first: each one waits in this array, which Boehm scans, and
 * its slot is cleared when it is taken. One call gives one 4 KB block's
 * worth at most, 256 of 16 bytes. */
#define ATOMIC_STASH 256
static void *atomic_stash[LISTS + 1][ATOMIC_STASH];
static int atomic_top[LISTS + 1];

static void *atomic_take(size_t granules) {
    if (atomic_top[granules] == 0) {
        void *list = NULL;
        GC_generic_malloc_many(granules * 16, GC_I_PTRFREE, &list);
        if (list == NULL) geng_crash("out of memory");
        while (list != NULL) {
            void *next = GC_NEXT(list);
            if (atomic_top[granules] < ATOMIC_STASH) atomic_stash[granules][atomic_top[granules]++] = list;
            else GC_FREE(list);
            list = next;
        }
    }
    int top = --atomic_top[granules];
    void *it = atomic_stash[granules][top];
    atomic_stash[granules][top] = NULL;
    return it;
}
#endif

#ifdef GENG_GC_STRESS
static unsigned long stress_copies;
#endif

static void *copy_alloc_from(size_t body, geng_header h, int atomic) {
#ifdef GENG_GC_STRESS
    /* A full collection inside a minor one, which Boehm may start at any
     * copy, now and then: what the weak entries' `reading` is for. */
    if (++stress_copies % (4 * (GENG_GC_STRESS)) == 0) GC_gcollect();
#else
    size_t granules = (body + 15) / 16;
    if (!atomic && granules <= LISTS) {
        void *it = lists[granules];
        if (it == NULL && (it = GC_malloc_many(granules * 16)) == NULL) geng_crash("out of memory");
        lists[granules] = GC_NEXT(it);
        /* Boehm scans the whole granule, and a list's object is not
         * always cleared: a body a word short of it leaves the last word
         * whatever was there (D898). */
        if (body <= granules * 16 - 8) ((uint64_t *) it)[granules * 2 - 1] = 0;
        return it;
    }
    if (atomic && granules <= LISTS) return atomic_take(granules);
#endif
    return old_alloc(body, h, atomic);
}

static void *copy_alloc(size_t body, geng_header h, int atomic) {
    void *it = copy_alloc_from(body, h, atomic);
    ORACLE(oracle_old(it, h, atomic));
    return it;
}

/* Most objects are a few words, and a call to `memcpy` for each cost more
 * than the copy. */
static inline void copy_body(char *to, const char *from, size_t body) {
    switch (body / 8) {
    case 1: __builtin_memcpy(to, from, 8); break;
    case 2: __builtin_memcpy(to, from, 16); break;
    case 3: __builtin_memcpy(to, from, 24); break;
    case 4: __builtin_memcpy(to, from, 32); break;
    case 5: __builtin_memcpy(to, from, 40); break;
    case 6: __builtin_memcpy(to, from, 48); break;
    default: memcpy(to, from, body); break;
    }
}

static void *forward(void *p);

/* A string's buffer, `b->buffer` of a `geng_bytes`, promoted with the bytes
 * up to `used` and no further (D613, m3-sweep.md §SW21): no string reaches
 * past `used`, and the room there is the room for an append in place that
 * an old string will rarely be given. The front's room is kept, since every
 * string over the buffer holds its offset into it. A buffer a view reached
 * first was copied whole by `forward`, which does not know a buffer from
 * other raw bytes. */
static void *forward_buffer(void *p) {
    if (!geng_young(p)) return p;
    char *object = p;
    geng_header h = ((geng_header *) object)[-1];
    if (GENG_HEADER_KIND(h) != GENG_KIND_RAW || pinned(object)) return forward(p);
#ifdef GENG_GC_STRESS
    check_object(object);
#endif
    geng_buffer *buf = p;
    size_t body = body_of(h, object);
    size_t keep = sizeof(geng_buffer) + (size_t) buf->used;
    if (keep + 16 > body) return forward(p);
    geng_header trimmed = GENG_HEADER_RAW(keep);
    char *copy = copy_alloc(keep, trimmed, 1);
    memcpy(copy, object, keep);
    ((geng_buffer *) copy)->capacity = buf->used;
    ((geng_header *) object)[-1] = (geng_header) (uintptr_t) copy | GENG_KIND_FORWARDED;
    *(uint64_t *) object = body;
    N.promoted += keep;
    return copy;
}

static void *forward(void *p) {
    if (!geng_young(p)) return p;
    char *object = p;
#ifdef GENG_GC_STRESS
    if (((uintptr_t) p & 7) != 0) check_object(object);
#endif
    geng_header h = ((geng_header *) object)[-1];
    if (GENG_HEADER_KIND(h) == GENG_KIND_FORWARDED) return (void *) (uintptr_t) (h & ~(geng_header) 7);
    if (pinned(object)) return p;
#ifdef GENG_GC_STRESS
    check_object(object);
#endif
    size_t body = body_of(h, object);
    if (GENG_HEADER_KIND(h) == GENG_KIND_BYTES) {
        /* A short string over a young buffer or a view into a young block
         * is promoted as one object with its bytes in itself, as
         * `geng_bytes_new` makes one, and leaves the buffer or block behind
         * (D612, m3-sweep.md §SW21): 48 bytes for a 7-digit number, where
         * the struct and a buffer of 32 bytes' room were 80, and a short
         * slice no longer keeps a long string. The bytes are where they
         * were in the nursery until the collection ends, even in a buffer or
         * block already forwarded, whose header and first word alone have
         * been written. A bytes transient has its bytes in itself, so this
         * never copies one away from its writer. */
        geng_bytes *b = (geng_bytes *) object;
        if (b->length <= GENG_INLINE_STRING && (b->buffer ? geng_young(b->buffer) : b->block && geng_young(b->block))) {
            size_t own = sizeof(geng_bytes) + (size_t) b->length;
            geng_bytes *copy = copy_alloc(own, GENG_HEADER_BYTES(own), 1);
            copy->length = b->length;
            copy->pad = b->pad;
            copy->data = (uint8_t *) (copy + 1);
            copy->buffer = NULL;
            copy->block = NULL;
            memcpy(copy + 1, b->data, (size_t) b->length);
            ((geng_header *) object)[-1] = (geng_header) (uintptr_t) copy | GENG_KIND_FORWARDED;
            *(uint64_t *) object = body;
            N.promoted += own;
            return copy;
        }
    }
    if (GENG_HEADER_KIND(h) == GENG_KIND_ARRAY && ((geng_array *) object)->form == GENG_ARRAY_VIEW) {
        /* A short view over a young block is promoted as an exact array of
         * its own items, as D612 promotes a short string, and leaves the
         * block behind. */
        geng_array_view *v = (geng_array_view *) object;
        size_t items = (size_t) v->a.length * v->a.size;
        if (items <= GENG_INLINE_ARRAY && geng_young(v->block)) {
            size_t own = GENG_BODY(sizeof(geng_array) + items);
            int flat = !v->a.pointers;
            geng_array *copy = copy_alloc(own, GENG_HEADER_ARRAY, flat);
            copy->length = v->a.length;
            copy->size = v->a.size;
            copy->pointers = v->a.pointers;
            copy->form = GENG_ARRAY_EXACT;
            copy->data = GENG_EXACT_ITEMS(copy, items);
            memcpy(copy->data, v->a.data, items);
            ((geng_header *) object)[-1] = (geng_header) (uintptr_t) copy | GENG_KIND_FORWARDED;
            *(uint64_t *) object = body;
            N.promoted += own;
            if (!flat) PUSH(N.copied, ((old_object) {copy, GENG_HEADER_ARRAY}));
            return copy;
        }
    }
    /* A string or bytes in neither a buffer nor a block points only into
     * itself or at a literal's bytes, so it is not scanned, whatever its
     * size (m3-closeout.md §CL18, D900): its text is never read as a
     * pointer. */
    int atomic = GENG_HEADER_KIND(h) == GENG_KIND_RAW ||
                 (GENG_HEADER_KIND(h) == GENG_KIND_ARRAY && !((geng_array *) object)->pointers && ((geng_array *) object)->form != GENG_ARRAY_VIEW) ||
                 (GENG_HEADER_KIND(h) == GENG_KIND_BYTES && ((geng_bytes *) object)->buffer == NULL &&
                  ((geng_bytes *) object)->block == NULL);
    char *copy = copy_alloc(body, h, atomic);
    copy_body(copy, object, body);
    /* What the program never wrote is the nursery's leftovers, which may
     * hold any old pointer, and Boehm reads every word of a copy that is not
     * atomic as one: a leftover word in an old row kept a page of old rows,
     * and one of those another, until nothing a `cat` scrolled away was
     * freed (D898, m4-puritty.md §VA7). So a copy is zeroed where its object
     * was not written. */
    if (GENG_HEADER_KIND(h) == GENG_KIND_ARRAY) {
        /* An exact array's or a buffer's items are in itself, and move with it. */
        geng_array *a = (geng_array *) copy;
        if (a->form == GENG_ARRAY_EXACT) a->data = GENG_EXACT_ITEMS(a, (size_t) a->length * a->size);
        else if (GENG_IS_BUFFER(a->form)) {
            a->data = GENG_BUFFER_ITEMS(a);
            /* An append writes only from `front` to `used`. */
            if (!atomic) {
                geng_array_buffer *buf = (geng_array_buffer *) a;
                memset(a->data, 0, (size_t) buf->front * a->size);
                memset(a->data + (size_t) buf->used * a->size, 0, (size_t) (a->length - buf->used) * a->size);
            }
        }
    }
    if (GENG_HEADER_KIND(h) == GENG_KIND_BYTES) {
        /* Its bytes in itself move with it. */
        geng_bytes *b = (geng_bytes *) copy;
        uintptr_t inside = (uintptr_t) b->data - ((uintptr_t) object + sizeof(geng_bytes));
        if (inside <= body - sizeof(geng_bytes)) {
            b->data = (uint8_t *) copy + sizeof(geng_bytes) + inside;
            /* Nothing is written past its last byte, which ends within a
             * word of the body's end. */
            size_t end = sizeof(geng_bytes) + inside + (size_t) b->length;
            if (!atomic && end < body) memset(copy + end, 0, body - end);
        }
    }
    ((geng_header *) object)[-1] = (geng_header) (uintptr_t) copy | GENG_KIND_FORWARDED;
    *(uint64_t *) object = body;
    N.promoted += body;
    if (!atomic) PUSH(N.copied, ((old_object) {copy, h}));
    return copy;
}

/* A young object an old one still points at, a pinned one, which the old
 * one is listed under if it is remembered weakly (Dnene197). */
#define TARGET(p)                           \
    do {                                    \
        young = 1;                          \
        if (old) PUSH(N.found, (char *) (p)); \
    } while (0)

#define FORWARD(slot)                       \
    do {                                    \
        void *moved = forward(slot);        \
        (slot) = moved;                     \
        if (geng_young(moved)) TARGET(moved); \
    } while (0)

/* A slot of the old array `object` still young after a collection,
 * remembered weakly, the array's cell taken at its first (D766). An offset
 * past 4 GB, which no array of fewer than 2^29 pointers has, is remembered
 * as the barrier remembers. */
static void remember_slot(char *object, int64_t *cell, char *slot) {
    uintptr_t at = (uintptr_t) (slot - object);
    if (at > UINT32_MAX) {
        PUSH(N.slots_next, ((old_slot) {object, (void **) slot}));
        return;
    }
    if (*cell < 0) *cell = cell_take(object);
    PUSH(N.weak_slots_next, ((weak_slot) {(uint32_t) *cell, (uint32_t) at}));
}

/* Every pointer in `object`, which `h` describes, forwarded; whether any is
 * still young, at a pinned object. An old array answers no: with `old` set,
 * each of its slots still young is remembered for the next collection on its
 * own, so that one young element does not keep the whole array to be scanned
 * again at every collection, n slots each time (m3-sweep.md §SW13). An item
 * already old, most of a large array's, is left as it is (D768). */
static int scan(char *object, geng_header h, int old) {
    int young = 0;
#ifdef GENG_GC_STRESS
    scanning = h;
#endif
    switch (GENG_HEADER_KIND(h)) {
    case GENG_KIND_WORDS: {
        void **w = (void **) object;
        for (uint64_t map = h >> 16; map != 0; map &= map - 1) FORWARD(w[__builtin_ctzll(map)]);
        break;
    }
    case GENG_KIND_LAYOUT: {
        const uint32_t *table = (const uint32_t *) (uintptr_t) (h & ~(geng_header) 7);
        for (uint32_t i = 0; i < table[1]; i++) {
            uint32_t at = table[2 + i];
            if (at & 4) {
                /* A pointer into what the field before it points at, which
                 * that field's entry has forwarded (D1014): taken again from
                 * it, an exact array's or a buffer's `data` being set when it
                 * is copied, and a view's rebased against its block, since
                 * the view's copy may not be scanned yet. */
                geng_array *link = *(geng_array **) (object + (at & ~(uint32_t) 7) - 8);
                char *items = (char *) link->data;
                if (link->form == GENG_ARRAY_VIEW) {
                    geng_array_view *v = (geng_array_view *) link;
                    if (geng_young(v->block)) {
                        char *was = (char *) v->block, *now = forward(was);
                        items = now + ((char *) v->a.data - was);
                        /* The block is this object's target as much as the
                         * view is, which may be old (Dnene197). */
                        if (geng_young(now)) TARGET(now);
                    }
                }
                *(char **) (object + (at & ~(uint32_t) 7)) = items;
                continue;
            }
            if (at & 1) {
                geng_slot *slot = (geng_slot *) (object + (at & ~(uint32_t) 1));
                if (slot->shape == GENG_P) FORWARD(slot->v.p);
            } else {
                FORWARD(*(void **) (object + at));
            }
        }
        break;
    }
    case GENG_KIND_ARRAY: {
        geng_array *a = (geng_array *) object;
        if (a->form == GENG_ARRAY_VIEW) {
            /* `data` is in `block`, and moves with it. */
            geng_array_view *v = (geng_array_view *) a;
            if (geng_young(v->block)) {
                char *was = (char *) v->block;
                char *now = forward(was);
                v->a.data = now + (v->a.data - was);
                v->block = (geng_array *) now;
                if (geng_young(now)) TARGET(now);
            }
            break;
        }
        int32_t from = 0, to = a->length;
        if (GENG_IS_BUFFER(a->form)) {
            from = ((geng_array_buffer *) a)->front;
            to = ((geng_array_buffer *) a)->used;
        }
        int64_t cell = -1;
        if (a->pointers == 1) {
            void **items = (void **) GENG_ITEMS(a);
            for (int32_t k = from; k < to; k++) {
                if (!geng_young(items[k])) continue;
                items[k] = forward(items[k]);
                if (geng_young(items[k])) {
                    if (old) remember_slot(object, &cell, (char *) &items[k]);
                    else young = 1;
                }
            }
        } else if (a->pointers == 2) {
            geng_slot *items = (geng_slot *) GENG_ITEMS(a);
            for (int32_t k = from; k < to; k++) {
                if (items[k].shape != GENG_P || !geng_young(items[k].v.p)) continue;
                items[k].v.p = forward(items[k].v.p);
                if (geng_young(items[k].v.p)) {
                    /* Tagged as the barrier tags a `geng_slot`. */
                    if (old) remember_slot(object, &cell, (char *) &items[k] + 1);
                    else young = 1;
                }
            }
        }
        break;
    }
    case GENG_KIND_BYTES: {
        /* `data` is in this struct, in `buffer`, in `block`, or in none of
         * the nursery (geng.h), and moves with the one it is in. */
#ifdef GENG_GC_STRESS
        /* Text a row allocated with a `geng_bytes`'s header, which is RAW's:
         * its characters would be read as the struct's pointers (geng-lang
         * m4-self-host.md §SH93). */
        if (h >> 3 < sizeof(geng_bytes)) geng_crash("geng-c-gc: a BYTES object too small for a geng_bytes; raw text is GENG_HEADER_RAW");
#endif
        geng_bytes *b = (geng_bytes *) object;
        uintptr_t data = (uintptr_t) b->data;
        uintptr_t inside = data - ((uintptr_t) object + sizeof(geng_bytes));
        int in_itself = inside <= body_of(h, object) - sizeof(geng_bytes);
        if (geng_young(b->data) && !in_itself) {
            char *block = b->buffer ? (char *) b->buffer : (char *) b->block;
            if (block == NULL || !geng_young(block)) geng_crash("the nursery: a String's bytes outside its block");
            /* Into `buffer` or `block`, which are targets below. */
            b->data = (uint8_t *) (b->buffer ? forward_buffer(block) : forward(block)) + (data - (uintptr_t) block);
            young |= geng_young(b->data);
        }
        b->buffer = forward_buffer(b->buffer);
        if (geng_young(b->buffer)) TARGET(b->buffer);
        FORWARD(b->block);
        break;
    }
    default:
        break;
    }
    return young;
}

/* THE COLLECTION */

static void neutralize(size_t k, size_t *cursor) {
    char *at = chunk_at(k), *end = at + CHUNK;
    /* A run of what is not pinned, fillers among it, made one filler, so
     * that a chunk kept for a few pinned objects walks in as many steps. */
    char *run = NULL;
    while (at < end) {
        geng_header h = *(geng_header *) at;
        char *next = at + 8 + body_of(h, at + 8);
        while (*cursor < N.pinned.count && N.pinned.items[*cursor] < at + 8) ++*cursor;
        int kept = *cursor < N.pinned.count && N.pinned.items[*cursor] == at + 8;
        if (GENG_HEADER_KIND(h) == GENG_KIND_FILLER || !kept) {
            if (run == NULL) run = at;
        } else if (run != NULL) {
            fill(run, at);
            run = NULL;
        }
        at = next;
    }
    if (run != NULL) fill(run, end);
}

/* The nursery's budget, in chunks, and Boehm's floor with it (D590,
 * m3-array.md §AR11). A full collection scans every chunk in use as a root,
 * so one that frees less than the budget spends more scanning than it frees:
 * left to itself Boehm sizes its heap by what survives, and a program whose
 * large blocks all die collects every few hundred KB of them. */
static void set_budget(size_t chunks) {
    N.budget = chunks;
    GC_set_min_bytes_allocd(chunks * CHUNK);
}

static void take_stock(void) {
    size_t free_count = 0;
    for (size_t k = 0; k < N.active; k++) free_count += N.state[k] == CHUNK_FREE;
    while (free_count < N.budget && N.active < CHUNKS) {
        geng_sys_commit(chunk_at(N.active), CHUNK);
        N.state[N.active++] = CHUNK_FREE;
        free_count++;
    }
    N.free_count = 0;
    for (size_t k = N.active; k-- > 0;)
        if (N.state[k] == CHUNK_FREE) N.free[N.free_count++] = (uint32_t) k;
    N.taken = 0;
    N.full = N.free_count == 0;
}

/* An old object still pointing at a pinned one after `scan`, remembered for
 * the next collections weakly (D766), under each pinned object the scan found
 * (Dnene197). */
static void remember_again(void *object, geng_header header) {
#ifdef GENG_GC_STRESS
    if (GC_base(object) != object) geng_crash("the nursery: a remembered object that is not Boehm's");
#endif
    if (N.found.count == 0) geng_crash("the nursery: an old object still young with no young object in it");
    uint32_t i;
    if (N.weak_free.count) {
        i = N.weak_free.items[--N.weak_free.count];
    } else {
        if (N.weak_used >= UINT32_MAX) geng_crash("the nursery: too many remembered objects");
        i = (uint32_t) N.weak_used++;
        if (i / CELL_CHUNK >= N.weak_chunks) {
            N.weak = realloc(N.weak, (N.weak_chunks + 1) * sizeof *N.weak);
            if (N.weak == NULL || (N.weak[N.weak_chunks] = calloc(CELL_CHUNK, sizeof(weak_entry))) == NULL) geng_crash("out of memory");
            N.weak_chunks++;
        }
    }
    weak_entry *e = weak_at(i);
    /* Plainly: malloc's memory is not scanned, so this keeps nothing. */
    e->link = object;
    e->header = header;
    e->read = N.minors;
    if (GC_general_register_disappearing_link(&e->link, object) == GC_NO_MEMORY) geng_crash("out of memory");
    if (++N.weak_live > N.weak_most) N.weak_most = N.weak_live;
    for (size_t k = 0; k < N.found.count; k++) target_list(N.found.items[k], i);
    N.found.count = 0;
}

/* A weak entry read again, by a collection that moves one of its targets:
 * dropped if its object is dead or no longer points at a pinned one, and
 * otherwise listed again under those it does, after the targets this
 * collection moved are taken out. */
static void weak_read(uint32_t i) {
    weak_entry *e = weak_at(i);
    if (e->read == WEAK_FREE || e->read == N.minors) return;
    e->read = N.minors;
    char *object = e->link;
    if (object == NULL) {
        N.weak_dropped++;
        weak_drop(i);
        return;
    }
    N.weak_read++;
#ifdef GENG_GC_STRESS
    scanning_from = "remembered";
#endif
    N.found.count = 0;
    reading = object;
    int young = scan(object, e->header, 1);
    reading = NULL;
    if (young) {
        for (size_t k = 0; k < N.found.count; k++) PUSH(N.relisted, ((weak_listing) {N.found.items[k], i}));
    } else {
        weak_drop(i);
    }
    N.found.count = 0;
}

#ifdef GENG_GC_STRESS
/* That an entry left unread, every target of it pinned, would be read to the
 * same pointers: what Dnene197 skips is nothing. A store into it since the
 * last collection went through the barrier, whose lists this one has read.
 * Only a word that was a young pointer is compared, which is all a read
 * changes: a post's counts are another thread's to change meanwhile (D897). */
static void weak_check(void) {
    static char *copy;
    static size_t room;
    for (size_t i = 0; i < N.weak_used; i++) {
        weak_entry *e = weak_at((uint32_t) i);
        if (e->read == WEAK_FREE || e->read == N.minors || e->link == NULL) continue;
        char *object = e->link;
        size_t body = body_of(e->header, object), size = GC_size(object);
        if (body > size) body = size;
        if (body > room) {
            room = 2 * body;
            copy = realloc(copy, room);
            if (copy == NULL) geng_crash("out of memory");
        }
        memcpy(copy, object, body);
        scanning_from = "remembered, held";
        reading = object;
        scan(object, e->header, 1);
        reading = NULL;
        N.found.count = 0;
        for (size_t at = 0; at + sizeof(void *) <= body; at += sizeof(void *)) {
            void *was, *is;
            memcpy(&was, copy + at, sizeof was);
            memcpy(&is, object + at, sizeof is);
            if (was != is && geng_young(was)) geng_crash("the nursery: a weak object left unread had something moved under it");
        }
    }
}
#endif

/* The static slots of the program's top-level values of a pointer shape
 * (`GENG_CAF`, Print.geng's defineCaf), a section of their own: precise
 * roots, forwarded in place, so that a value computed young is promoted by
 * the next collection and not pinned by its slot for good (D767). The
 * runtime has one slot of its own, always empty, so that the section is
 * there in a program with none: they were weak references once, which gcc's
 * link for Windows leaves undefined (m4-windows.md §WN14). */
static void *no_caf GENG_CAF;
#ifdef _WIN32
/* GNU ld names a section's ends on Windows and LLVM's lld does not, so they
 * are marked by a slot of the runtime's on either side, always empty. */
static void *cafs_before[1] __attribute__((section("geng_cafs$a"), used));
static void *cafs_after[1] __attribute__((section("geng_cafs$z"), used));
#define CAFS_START (cafs_before + 1)
#define CAFS_STOP (cafs_after + 0)
#else
extern void *__start_geng_cafs[];
extern void *__stop_geng_cafs[];
#define CAFS_START __start_geng_cafs
#define CAFS_STOP __stop_geng_cafs
#endif

static __attribute__((noinline)) void minor_scan(void) {
    close_chunk();
    N.minors++;
    geng_nursery_epoch++;
    N.old_since_minor = 0;
    N.scanned_roots = 0;
    N.pinned.count = 0;

    /* 1. What may point into the nursery, and so pins. The registers were
     * pushed by `minor`, whose frame is above this one. */
    consider_range(__builtin_frame_address(0), N.stack_high);
    for (size_t r = 0; r < N.statics.count; r += 2) {
        const uintptr_t *p = (const uintptr_t *) N.statics.items[r], *end = (const uintptr_t *) N.statics.items[r + 1];
        for (; p < end; p++)
            if (p != (const uintptr_t *) &geng_nursery_next && p != (const uintptr_t *) &geng_nursery_limit &&
                p != (const uintptr_t *) &geng_nursery_base)
                consider(*p);
        N.scanned_roots += (uintptr_t) end - N.statics.items[r];
    }
    N.any_free.count = 0;
    for (size_t i = 0; i < N.any_used; i++) {
        void *object = N.any[i / ANY_CHUNK][i % ANY_CHUNK];
        if (object == NULL) {
            PUSH(N.any_free, i);
            continue;
        }
        consider_range(object, (char *) object + GC_size(object));
    }
    pin_candidates();
    N.pinned_total += N.pinned.count;

    /* 2. The roots precise: the pinned objects, the top-level values, the
     * remembered slots and old objects; then what was copied, until nothing
     * is left. */
    N.weak_slots_next.count = 0;
    size_t pinned_bytes = 0;
    for (size_t i = 0; i < N.pinned.count; i++) {
        char *object = N.pinned.items[i];
        pinned_bytes += 8 + body_of(((geng_header *) object)[-1], object);
#ifdef GENG_GC_STRESS
        scanning_from = "pinned";
#endif
        scan(object, ((geng_header *) object)[-1], 0);
    }
    for (void **c = CAFS_START; c < CAFS_STOP; c++) *c = forward(*c);
    N.slots_next.count = 0;
#ifdef GENG_GC_STRESS
    scanning_from = "remembered slot's";
    scanning = 0;
#endif
    /* A weak slot whose array is dead is dropped before its memory is read
     * (D766). */
    for (size_t i = 0; i < N.weak_slots.count; i++) {
        weak_slot w = N.weak_slots.items[i];
        char *object = *cell_at(w.cell);
        if (object == NULL) {
            N.weak_dropped++;
            continue;
        }
        void **at = (void **) (object + (w.at & ~(uint32_t) 1));
        if (w.at & 1) {
            geng_slot *slot = (geng_slot *) at;
            if (slot->shape != GENG_P) continue;
            at = &slot->v.p;
        }
        reading = object;
        *at = forward(*at);
        reading = NULL;
        if (geng_young(*at)) {
            PUSH(N.weak_slots_next, w);
            cell_keep(w.cell);
        }
    }
    for (size_t i = 0; i < N.slots.count; i++) {
        old_slot s = N.slots.items[i];
        void **at = s.slot;
        if ((uintptr_t) s.slot & 1) {
            /* A `geng_slot` (geng_write_barrier_slot), a pointer only while
             * its shape says so. */
            geng_slot *slot = (geng_slot *) ((uintptr_t) s.slot & ~(uintptr_t) 1);
            if (slot->shape != GENG_P) continue;
            at = &slot->v.p;
        }
        *at = forward(*at);
        if (geng_young(*at)) PUSH(N.slots_next, s);
    }
    /* The weak objects (Dnene197): a target this collection pins has not
     * moved, and its entries are not read; one it does not pin moves, and
     * every entry under it is read, once whatever else it is under. */
    size_t kept = 0;
    for (size_t t = 0; t < N.targets.count; t++) {
        weak_target g = N.targets.items[t];
        if (pinned(g.target)) {
            N.targets.items[kept++] = g;
            continue;
        }
        for (size_t k = 0; k < g.entries.count; k++) weak_read(g.entries.items[k]);
        free(g.entries.items);
    }
    N.targets.count = kept;
    targets_index();
    for (size_t k = 0; k < N.relisted.count; k++) target_list(N.relisted.items[k].target, N.relisted.items[k].entry);
    N.relisted.count = 0;
    for (size_t i = 0; i < N.remembered.count; i++) {
        old_object o = N.remembered.items[i];
#ifdef GENG_GC_STRESS
        scanning_from = "remembered";
#endif
        N.found.count = 0;
        if (scan(o.object, o.header, 1)) remember_again(o.object, o.header);
    }
    N.remembered.count = 0;
#ifdef GENG_LIBRARY
    /* A handle the host holds is a root (ffi.md F4), and its object moves. */
    geng_embed_minor_roots(forward);
#endif
    while (N.copied.count > 0) {
        old_object o = N.copied.items[--N.copied.count];
#ifdef GENG_GC_STRESS
        scanning_from = "copied";
#endif
        N.found.count = 0;
        reading = o.object;
        int young = scan(o.object, o.header, 1);
        reading = NULL;
        if (young) remember_again(o.object, o.header);
    }
#ifdef GENG_GC_STRESS
    /* Last, since an object left unread may be one the barrier remembered
     * whole, which the steps above read (Dnene197). */
    weak_check();
#endif

    /* 3. The chunks: one with a pinned object kept, the rest of it a filler,
     * and every other free. */
    size_t cursor = 0;
    for (size_t k = 0; k < N.active; k++) {
        if (N.state[k] == CHUNK_FREE) continue;
        if (N.pins[k]) {
            neutralize(k, &cursor);
            N.state[k] = CHUNK_PINNED;
        } else {
            N.state[k] = CHUNK_FREE;
#ifdef GENG_GC_STRESS
            /* A pointer the program leaves unset reads as one into the
             * nursery that is not to an object (check_object). */
            uintptr_t *w = (uintptr_t *) chunk_at(k);
            for (size_t j = 0; j < CHUNK / 8; j++) w[j] = geng_nursery_base + 4;
#endif
        }
    }
    for (size_t k = 0; k < N.active; k++) N.pins[k] = 0;
    N.pinned.count = 0;

#define SWAP(a, b)              \
    do {                        \
        __typeof__(a) t = (a);  \
        (a) = (b);              \
        (b) = t;                \
    } while (0)
    SWAP(N.slots, N.slots_next);
    SWAP(N.weak_slots, N.weak_slots_next);
    N.slots_next.count = 0;
    N.weak_slots_next.count = 0;
    cells_release();

    /* What a collection scans whatever it frees, the roots and the pinned
     * objects, is at most what the program allocates before the next one. */
    size_t roots = (N.scanned_roots + pinned_bytes) / CHUNK + 1;
    set_budget(roots > N.least ? roots : N.least);
    take_stock();
}

/* GENG_GC_PAUSES=<file> (m4-puritty.md §VA7): every collection's wall time,
 * one line each, written at exit. A minor collection's time includes a full
 * one Boehm runs inside it (while promoting), which is written as well,
 * marked nested; a full collection outside a minor one is a pause of its own.
 * A start is on CLOCK_MONOTONIC, which `Time.monotonic` reads (D894). */
typedef struct {
    char kind; /* 'm' minor, 'f' full */
    char nested;
    uint64_t start, ns, mark_ns, bytes;
} gc_pause;

static struct {
    int on, in_minor;
    uint64_t full_start, mark_start, mark_ns;
    VECTOR(gc_pause) log;
} P;

static uint64_t pause_clock(void) { return geng_sys_clock_ns(); }

static void pause_event(GC_EventType event) {
    uint64_t now = pause_clock();
    if (event == GC_EVENT_START) {
        P.full_start = now;
        P.mark_ns = 0;
    } else if (event == GC_EVENT_MARK_START) {
        P.mark_start = now;
    } else if (event == GC_EVENT_MARK_END) {
        P.mark_ns += now - P.mark_start;
    } else if (event == GC_EVENT_END) {
        PUSH(P.log, ((gc_pause) {'f', (char) P.in_minor, P.full_start, now - P.full_start, P.mark_ns, GC_get_heap_size()}));
    }
}

static void write_pauses(void) {
    FILE *out = open_report(runtime_env("GENG_GC_PAUSES"));
    if (out == NULL) return;
    fprintf(out, "# kind nested start_us ns mark_ns bytes\n");
    for (size_t i = 0; i < P.log.count; i++) {
        gc_pause p = P.log.items[i];
        fprintf(out, "%c %d %llu %llu %llu %llu\n", p.kind, p.nested, (unsigned long long) (p.start / 1000), (unsigned long long) p.ns,
                (unsigned long long) p.mark_ns, (unsigned long long) p.bytes);
    }
    fclose(out);
}

static void pauses_start(void) {
    if (runtime_env("GENG_GC_PAUSES") == NULL) return;
    P.on = 1;
    GC_set_on_collection_event(pause_event);
    atexit(write_pauses);
}

/* The registers pushed into this frame, which `minor_scan` scans from below. */
static __attribute__((noinline)) void minor(void) {
    __builtin_unwind_init();
    GC_word divisor = GC_get_free_space_divisor();
    unsigned long long promoted = N.promoted;
    GC_disable();
    GC_set_free_space_divisor(DURING_MINOR_DIVISOR);
    ORACLE(oracle_minor(1));
    if (P.on) {
        uint64_t promoted = N.promoted, start = pause_clock();
        P.in_minor = 1;
        minor_scan();
        P.in_minor = 0;
        PUSH(P.log, ((gc_pause) {'m', 0, start, pause_clock() - start, 0, N.promoted - promoted}));
    } else {
        minor_scan();
    }
    ORACLE(oracle_minor(0));
    GC_set_free_space_divisor(divisor);
    GC_enable();
    if (geng_gc_room() <= N.promoted - promoted) {
        fulls_after_minor++;
        GC_gcollect();
    }
    __asm__ volatile("" ::: "memory");
}

/* BOEHM'S ROOTS: the chunks in use and the old objects the lists keep. */

static GC_push_other_roots_proc pushed_before;

/* Boehm's `GC_push_all`, but not on a full mark stack, where it aborts: Boehm
 * scans the threads' stacks first, and a deep one overflows the mark stack
 * before this runs (D787, m3-closeout.md §CL28). In `geng_gc.c`. */
extern void geng_gc_push_range(void *bottom, void *top);

/* What of a young object, its header at `p` and its end at `next`, Boehm
 * reads at a full collection: from `p` to the answer, which is `p` for
 * nothing, and from `*from` to `*to` besides. Only its pointers, as far as
 * its header tells them cheaply (geng-lang Dnene150, m3-remset.md §RS17,
 * F2 of §RS16): an object `forward` would copy atomic is not read, a view
 * or a bytes struct is read without what follows it, and a buffer of
 * pointers is read as its struct and its items from `front` up to `used`,
 * the only ones an append writes. A young string's bytes, a number array's
 * items and a buffer's room had been read whole, and a word among them that
 * was an old object's address kept it: D898's leftover word, which D898
 * closed for a promoted copy, in the nursery. A record's words are read
 * whole, as before, and so is a forwarding header, which names its copy. */
static char *young_read(char *p, char *next, char **from, char **to) {
    geng_header h = *(geng_header *) p;
    char *object = p + 8, *end = next;
    *from = *to = NULL;
    switch (GENG_HEADER_KIND(h)) {
    case GENG_KIND_FILLER:
    case GENG_KIND_RAW: return p;
    case GENG_KIND_BYTES: {
        geng_bytes *b = (geng_bytes *) object;
        if (b->buffer == NULL && b->block == NULL) return p;
        end = object + sizeof(geng_bytes);
        break;
    }
    case GENG_KIND_ARRAY: {
        geng_array *a = (geng_array *) object;
        if (a->form == GENG_ARRAY_VIEW) {
            end = object + sizeof(geng_array_view);
            break;
        }
        if (!a->pointers) return p;
        if (GENG_IS_BUFFER(a->form)) {
            geng_array_buffer *buf = (geng_array_buffer *) a;
            *from = GENG_BUFFER_ITEMS(buf) + (size_t) buf->front * a->size;
            *to = GENG_BUFFER_ITEMS(buf) + (size_t) buf->used * a->size;
            end = object + sizeof(geng_array_buffer);
        }
        break;
    }
    default: break;
    }
    return end < next ? end : next;
}

/* A chunk's objects as Boehm's roots: not its fillers, nor, in the chunk
 * being allocated in, what is past the bump pointer (geng-lang Dnene149,
 * m3-remset.md §RS14), nor what of an object is not a pointer (Dnene150,
 * `young_read`). A filler covers dead objects whose words a minor leaves in
 * place, and a reused chunk holds its last use's words past the bump
 * pointer; while the chunk is kept, those words would hold whatever Boehm
 * later allocates at the address they name. Walked by the headers from the
 * chunk's start, as the minor's own pinning walk does; a forwarding header,
 * which a full collection inside a minor meets, gives its object's size as a
 * filler does. Runs of objects read whole are pushed as one range. */
static void push_chunk_objects(size_t c) {
    char *p = chunk_at(c), *end = p + CHUNK;
    char *limit = (geng_nursery_next != NULL && (char *) geng_nursery_limit == end) ? geng_nursery_next : end;
    char *run = NULL;
    while (p + 8 <= limit) {
        geng_header h = *(geng_header *) p;
        char *next = p + 8 + body_of(h, p + 8);
        if (next > limit) next = limit;
        char *from, *to;
        char *read = young_read(p, next, &from, &to);
        if (read > p && run == NULL) run = p;
        if (read < next && run != NULL) {
            if (read > run) geng_gc_push_range(run, read);
            run = NULL;
        }
        if (from < to) geng_gc_push_range(from, to);
        p = next;
    }
    if (run != NULL) geng_gc_push_range(run, p);
}

/* THE STACK BELOW THE MARK, CLEARED (geng-lang Dnene152, m3-remset.md §RS20).
 * Boehm reads the collecting thread's stack from inside the frames it builds
 * to push it, a few hundred bytes below the frame the collection event runs
 * in; their unwritten slots hold what deeper calls, since returned, left
 * there, and a full collection kept what those words point to: 9.3 MB of
 * json-deep's 29 MB at one. The page below the event's frame is zeroed when
 * marking starts, on the program's thread, where the runtime knows the
 * stack's floor; in a library the host's stack is not known, and is left. */
#define BELOW_MARK_CLEARED ((size_t) 4 << 10)
static GC_on_collection_event_proc mark_event_before;
#ifndef GENG_LIBRARY
/* The lowest address of the program thread's stack, above its guard. */
static char *stack_low;

static __attribute__((noinline)) void clear_below(size_t bytes) {
    volatile char *below = __builtin_alloca(bytes);
    memset((char *) below, 0, bytes);
    __asm__ volatile("" : : "r"(below) : "memory");
}
#endif

static void mark_event(GC_EventType event) {
    if (mark_event_before) mark_event_before(event);
#ifndef GENG_LIBRARY
    if (event != GC_EVENT_MARK_START) return;
    char *sp = __builtin_frame_address(0);
    if (N.stack_high != NULL && stack_low != NULL && sp < N.stack_high && sp > stack_low &&
        (size_t) (sp - stack_low) > BELOW_MARK_CLEARED + ((size_t) 64 << 10))
        clear_below(BELOW_MARK_CLEARED);
#endif
}

static void push_nursery(void) {
    ORACLE(oracle_stack_read(__builtin_frame_address(0)));
    if (pushed_before) pushed_before();
#ifdef GENG_LIBRARY
    geng_embed_push_roots();
#endif
    for (size_t k = 0; k < N.active; k++)
        if (N.state[k] != CHUNK_FREE) push_chunk_objects(k);
#define PUSH_VECTOR(v) \
    if ((v).count) geng_gc_push_range((v).items, (v).items + (v).count)
    PUSH_VECTOR(N.slots);
    PUSH_VECTOR(N.slots_next);
    PUSH_VECTOR(N.remembered);
    PUSH_VECTOR(N.copied);
}

/* The writable segments of the object this runtime is in, which `data`, an
 * address in it, finds: the program's executable, or a library's `.so`, whose
 * static slots hold its top-level values (m3-embed.md §EM3). The other
 * objects hold none of the program's values, and neither do Boehm's own
 * tables, linked into the same object: 1.17 MB of its 1.36 MB, scanned at
 * every minor collection for nothing until they were cut out (D734, §SG11).
 * Boehm's `geng_gc.c` says where they are. The top-level values of a pointer
 * shape are cut out too, being roots of their own (D767). */
extern char *const geng_gc_tables_low, *const geng_gc_tables_high;

/* [low, high) taken out of the statics' ranges. */
static void statics_leave_out(uintptr_t low, uintptr_t high) {
    if (low >= high) return;
    VECTOR(uintptr_t) kept = {0};
    for (size_t r = 0; r < N.statics.count; r += 2) {
        uintptr_t a = N.statics.items[r], b = N.statics.items[r + 1];
        if (high <= a || low >= b) {
            PUSH(kept, a);
            PUSH(kept, b);
            continue;
        }
        if (a < low) {
            PUSH(kept, a);
            PUSH(kept, low);
        }
        if (high < b) {
            PUSH(kept, high);
            PUSH(kept, b);
        }
    }
    free(N.statics.items);
    N.statics.items = kept.items;
    N.statics.count = kept.count;
    N.statics.capacity = kept.capacity;
}

static void program_statics(uintptr_t low, uintptr_t high) {
    PUSH(N.statics, low);
    PUSH(N.statics, high);
}

static void write_stats(void) {
    FILE *out = open_report(runtime_env("GENG_NURSERY_STATS"));
    if (out == NULL) return;
    unsigned long long young = N.young_bytes + (geng_nursery_next != NULL ? (unsigned long long) (geng_nursery_next - (geng_nursery_limit - CHUNK)) : 0);
    fprintf(out, "minors %llu\nold_minors %llu\npromoted_bytes %llu\npinned %llu\nchunks %zu\ncollections %lu\nheap_bytes %lu\nlarge_bytes %llu\nany_bytes %llu\n", N.minors, N.old_minors, N.promoted,
            N.pinned_total, N.active, (unsigned long) GC_get_gc_no(), (unsigned long) GC_get_heap_size(), N.large, N.any_bytes);
    fprintf(out, "weak_dropped %llu\ncells_most %llu\nweak_most %llu\nweak_read %llu\n", N.weak_dropped, N.cells_most, N.weak_most, N.weak_read);
    fprintf(out, "fulls_after_minor %llu\nearly_minors %llu\n", fulls_after_minor, early_minors);
    fprintf(out, "nursery_least_bytes %zu\n", N.least * CHUNK);
    fprintf(out, "dropped_buffers %llu\ndropped_bytes %llu\n", dropped_buffers, dropped_bytes);
    fprintf(out, "dropped_owned %llu\ndropped_owned_bytes %llu\n", dropped_owned, dropped_owned_bytes);
    fprintf(out, "outgrown_buffers %llu\noutgrown_bytes %llu\n", outgrown_buffers, outgrown_bytes);
    fprintf(out, "appended_buffers %llu\nappended_bytes %llu\n", appended_buffers, appended_bytes);
    fprintf(out, "young_bytes %llu\nold_bytes %llu\nallocated_bytes %llu\nboehm_total_bytes %lu\n", young, N.old_bytes, young + N.large + N.any_bytes + N.old_bytes, (unsigned long) GC_get_total_bytes());
    fclose(out);
}

static void nursery_start(void) {
    const char *budget = runtime_env("GENG_NURSERY");
    size_t bytes = budget ? strtoull(budget, NULL, 10) : BUDGET;
    N.least = bytes / CHUNK > 0 ? bytes / CHUNK : 1;
    set_budget(N.least);
    char *reserve = geng_sys_reserve(RESERVE, 0);
    if (reserve == NULL) geng_crash("the nursery: no reservation");
    N.state = calloc(CHUNKS, 1);
    N.pins = calloc(CHUNKS, 1);
    N.marked = calloc(CHUNKS, 1);
    N.marks = geng_sys_reserve(RESERVE / 64, 1);
    if (N.marks == NULL) geng_crash("the nursery: no reservation");
    N.free = calloc(CHUNKS, sizeof *N.free);
    if (N.state == NULL || N.pins == NULL || N.free == NULL) geng_crash("out of memory");
    geng_sys_statics((void *) &geng_nursery_next, program_statics);
    statics_leave_out((uintptr_t) geng_gc_tables_low, (uintptr_t) geng_gc_tables_high);
    statics_leave_out((uintptr_t) CAFS_START, (uintptr_t) CAFS_STOP);
    pushed_before = GC_get_push_other_roots();
    GC_set_push_other_roots(push_nursery);
    if (runtime_env("GENG_NURSERY_STATS")) atexit(write_stats);
    pauses_start();
    geng_nursery_base = (uintptr_t) reserve;
    geng_nursery_span = RESERVE;
    take_stock();
    mark_event_before = GC_get_on_collection_event();
    GC_set_on_collection_event(mark_event);
    ORACLE(oracle_start());
}

/* The program thread's stack, which a collection scans to its top. */
static void nursery_thread(char *stack_high) { N.stack_high = stack_high; }

#ifdef GENG_LIBRARY
uint64_t geng_nursery_minors(void) { return N.minors; }
#endif

#endif

/* D521: with interior pointers off, a pointer in the heap keeps an object only
 * where it points into the object's first 4 KB, and Boehm adds no byte to the
 * end of every object for a pointer one past it. A pointer on a stack or in a
 * register keeps any object it points into, which Boehm always allows. */
#define GENG_DISPLACEMENTS 4096

#if defined(GENG_ORACLE) && !defined(GENG_NO_NURSERY)
#include "geng-oracle.c"
#endif

#ifdef GENG_LIBRARY

/* A LIBRARY'S START (D616): Boehm single-threaded, its one stack the
 * library's, whichever thread is on it; run on that stack by the boundary's
 * init. */
void geng_library_start(char *stack_high) {
    GC_set_free_space_divisor(1);
    GC_set_all_interior_pointers(0);
    /* Before GC_INIT, which otherwise takes the process's main stack for its
     * one stack, and collects from here to the bottom of that (misc.c's
     * GC_init leaves a bottom already set alone). */
    struct GC_stack_base base = {stack_high};
    GC_set_stackbottom(NULL, &base);
    GC_INIT();
    for (size_t n = 1; n < GENG_DISPLACEMENTS; n++) GC_register_displacement(n);
    nursery_start();
    nursery_thread(stack_high);
}

void geng_library_crashed(void) {
    catching = NULL;
    slow_depth = 0;
}

void geng_library_collect(void) {
    SLOW_ENTER();
    minor();
    GC_gcollect();
    SLOW_LEAVE();
}

#else

/* THE PROGRAM'S THREAD (D489), which the platform makes (`geng_sys.h`). */

/* The lowest address of the program thread's stack, above its guard:
 * `stack_low`, declared with the clearing below the mark. */

static const char exhausted[] = "stack exhausted: the program recursed deeper than its 1 GiB stack";

/* What the slow path keeps back inside a catch (D618's reserve, D764): it is
 * not begun with less of the stack left, so a recursion that allocates on
 * every frame is caught here before it can reach the guard inside a
 * collection. */
#define STACK_RESERVE ((ptrdiff_t) 256 << 10)

static void slow_enter(void) {
    if (catching != NULL && slow_depth == 0 && stack_low != NULL &&
        (char *) __builtin_frame_address(0) - stack_low < STACK_RESERVE) {
        caught_exhausted = 1;
        caught("", exhausted, (int) sizeof exhausted - 1);
    }
    slow_depth++;
}

char *geng_catch_frame(void) { return catching != NULL ? catching_frame : NULL; }

void geng_program_stack(char *low, char *high) {
    stack_low = low;
    nursery_thread(high);
}

/* A fault in the guard: caught, if a catch is open outside the runtime's
 * slow path, or the crash. */
_Noreturn void geng_stack_exhausted(void) {
    if (catching != NULL && slow_depth == 0) {
        caught_exhausted = 1;
        caught("", exhausted, (int) sizeof exhausted - 1);
    }
    static const char message[] = "stack exhausted: the program recursed deeper than its 1 GiB stack\n";
    geng_sys_die(message, sizeof message - 1);
}

int geng_main(int argc, char **argv, int (*entry)(int argc, char **argv)) {
    GC_set_markers_count(1);
    /* Before GC_INIT, which reads GC_FREE_SPACE_DIVISOR over it. */
    GC_set_free_space_divisor(1);
    GC_set_all_interior_pointers(0);
    GC_INIT();
    for (size_t n = 1; n < GENG_DISPLACEMENTS; n++) GC_register_displacement(n);
    nursery_start();
    return geng_sys_program(entry, argc, argv);
}

#endif

/* CRASHES */

/* Back to the catch with the message, which is kept until it has made it a
 * `String`. On Linux the jump restores the signal mask, so a fault's handler
 * jumping out leaves its signal unblocked (`linux/geng_platform.h`). */
static __thread char caught_message[1024];
static __thread int caught_length;

static _Noreturn void caught(const char *where, const char *message, int length) {
    int n = snprintf(caught_message, sizeof caught_message, "%s%s%.*s", where, *where ? ": " : "", length, message);
    caught_length = n < 0 ? 0 : n < (int) sizeof caught_message ? n : (int) sizeof caught_message - 1;
    GENG_LONGJMP(*catching);
}

#define CATCH(where, message, length) \
    if (catching != NULL && slow_depth == 0) caught((where), (message), (length))

void *geng_catch(void (*job)(void *arg), void *arg) {
    geng_jump here;
    geng_jump *outer = catching;
    char *outer_frame = catching_frame;
    if (GENG_SETJMP(here) == 0) {
        catching = &here;
        catching_frame = __builtin_frame_address(0);
        job(arg);
        catching = outer;
        catching_frame = outer_frame;
        return NULL;
    }
    catching = outer;
    catching_frame = outer_frame;
#ifndef GENG_LIBRARY
    if (caught_exhausted) {
        caught_exhausted = 0;
        char *below = (char *) (((uintptr_t) __builtin_frame_address(0) - (64 << 10)) & ~(uintptr_t) 4095);
        geng_sys_stack_recovered(stack_low, below);
    }
#endif
    geng_bytes *text = geng_alloc(sizeof *text + (size_t) caught_length, GENG_HEADER_BYTES(sizeof *text + (size_t) caught_length));
    text->length = caught_length;
    text->pad = 0;
    text->data = (uint8_t *) (text + 1);
    text->buffer = NULL;
    text->block = NULL;
    memcpy(text->data, caught_message, (size_t) caught_length);
    return text;
}

_Noreturn void geng_crash(const char *message) {
    CATCH("", message, (int) strlen(message));
#ifdef GENG_LIBRARY
    geng_embed_crash("", message, (int) strlen(message));
#endif
    fflush(stdout);
    geng_std_write(2, message, strlen(message));
    geng_std_write(2, "\n", 1);
    exit(1);
}

_Noreturn void geng_crash_todo(const char *where, void *message) {
    geng_bytes *text = message;
    CATCH(where, (const char *) text->data, (int) text->length);
#ifdef GENG_LIBRARY
    geng_embed_crash(where, (const char *) text->data, (int) text->length);
#endif
    fflush(stdout);
    geng_std_write(2, "Error: ", 7);
    geng_std_write(2, where, strlen(where));
    geng_std_write(2, "\n\n", 2);
    geng_std_write(2, text->data, (size_t) text->length);
    geng_std_write(2, "\n", 1);
    exit(1);
}

/* HANDLES (D516) */

void *geng_handle_box(geng_slot value) {
    geng_slot *box = value.shape == GENG_P ? geng_alloc(sizeof *box, GENG_HEADER_WORDS(geng_slot) | GENG_HEADER_POINTER(geng_slot, v.p))
                                           : geng_alloc_atomic(sizeof *box, GENG_HEADER_RAW(sizeof *box));
    *box = value;
    return box;
}

static const char *const shape_names[] = {
    "an Int8 or a UInt8", "an Int16 or a UInt16", "an Int, a UInt32, a Char or an enum", "an Int64 or a UInt64",
    "a Float32", "a Float", "{}", "a value in the heap",
};

/* A slot of the wrong shape at a boundary: the message is what a catch is
 * handed, and with `Error: ` before it what standard error is. */
static _Noreturn void shape_crash(const char *message, int n) {
    n = n < 0 ? 0 : n < 512 ? n : 511;
    CATCH("", message, n);
#ifdef GENG_LIBRARY
    geng_embed_crash("", message, n);
#endif
    fflush(stdout);
    geng_std_write(2, "Error: ", 7);
    geng_std_write(2, message, (size_t) n);
    geng_std_write(2, "\n", 1);
    exit(1);
}

static const char *held_name(int32_t shape) { return shape >= 0 && shape <= GENG_P ? shape_names[shape] : "no Geng value"; }

static geng_slot handle_open(void *place, void *handle, int32_t shape) {
    geng_slot *box = handle;
    if (box == NULL || box->shape != shape) {
        geng_bytes *where = place;
        char message[512];
        int n = snprintf(message, sizeof message, "the Handle at %.*s holds %s where its type asks for %s", (int) where->length, where->data,
                         box == NULL ? "nothing" : held_name(box->shape), shape_names[shape]);
        shape_crash(message, n);
    }
    return *box;
}

_Noreturn void geng_crash_emitted(int32_t held, int32_t asked) {
    char message[512];
    int n = snprintf(message, sizeof message, "a value emitted into a Source is %s where its type asks for %s", held_name(held), shape_names[asked]);
    shape_crash(message, n);
}

#define GENG_HANDLE_OPEN(S) \
    geng_slot geng_handle_open_##S(void *place, void *handle) { return handle_open(place, handle, GENG_##S); }
GENG_HANDLE_OPEN(I1)
GENG_HANDLE_OPEN(I2)
GENG_HANDLE_OPEN(I4)
GENG_HANDLE_OPEN(I8)
GENG_HANDLE_OPEN(F4)
GENG_HANDLE_OPEN(F8)
GENG_HANDLE_OPEN(U)
GENG_HANDLE_OPEN(P)

/* ARRAYS */

/* The transient's `LAYOUT` (geng.h, D1014): `link`, and `items` interior to
 * it. A header holds the table's address in its upper bits. */
const uint32_t geng_transient_layout[] __attribute__((aligned(8))) = {
    sizeof(geng_transient), 2, offsetof(geng_transient, link), GENG_LAYOUT_INTERIOR(geng_transient, items)};

/* D1026 (geng-lang m4-free.md): the buffer of a builder the drop pass has
 * proved nothing reads again, given back to Boehm, so that the next block of
 * its size is this one rather than more heap. The proof is the compiler's;
 * these are the conditions under which giving it back is safe whatever the
 * proof is about:
 *
 *   - the handle owns its buffer, on this thread: a `FROZEN` one's may be an
 *     `Array` that `toArray` handed out, and one already dropped is frozen;
 *   - the buffer holds no pointers, so that no remembered slot of the
 *     nursery's is in it (m3-remset.md);
 *   - it is old, since a young one is the nursery's to reclaim, and it is the
 *     start of a block of Boehm's.
 *
 * Otherwise nothing is done and the collector frees it, as before. A dropped
 * handle is frozen on an empty array of its element's size, so a second drop
 * does nothing and a read through it, which the proof rules out, finds no
 * items rather than freed memory. */
static geng_array dropped_buffers_of[4] = {
    {0, 1, 0, GENG_ARRAY_EXACT, (char *) &dropped_buffers_of[1]},
    {0, 2, 0, GENG_ARRAY_EXACT, (char *) &dropped_buffers_of[2]},
    {0, 4, 0, GENG_ARRAY_EXACT, (char *) &dropped_buffers_of[3]},
    {0, 8, 0, GENG_ARRAY_EXACT, (char *) &dropped_buffers_of[3] + sizeof(geng_array)},
};

void geng_tr_drop(void *transient) {
    geng_transient *t = transient;
    if (t->state != GENG_TR_MINE) return;
    geng_array *buffer = t->link;
    if (buffer == NULL || buffer->pointers != 0 || geng_young(buffer)) return;
    int which = buffer->size == 1 ? 0 : buffer->size == 2 ? 1 : buffer->size == 4 ? 2 : buffer->size == 8 ? 3 : -1;
    if (which < 0 || GC_base(buffer) != (void *) buffer) return;
    size_t bytes = GC_size(buffer);
    t->state = GENG_TR_FROZEN;
    t->key = 0;
    t->live = 0;
    t->room = 0;
    t->link = &dropped_buffers_of[which];
    t->items = dropped_buffers_of[which].data;
#ifdef GENG_GC_STRESS
    memset((void *) buffer, 0xA5, bytes);
#endif
    ORACLE(oracle_freed(buffer, 1));
    GC_free(buffer);
    dropped_buffers++;
    dropped_bytes += bytes;
}

/* D1051 (geng-lang m4-memory-proofs.md §MP4.1): the buffer a write outgrew,
 * which its handle owned and nothing else reads, given back under
 * `geng_tr_drop`'s tests: it holds no pointers (no remembered slot can be in
 * it), it is old (a young one is the nursery's), and it is the start of a
 * block of Boehm's (the empty arrays a drop freezes a handle on are not). */
void geng_tr_outgrown(void *buffer) {
    geng_array *old = buffer;
    if (old->pointers != 0 || geng_young(old) || GC_base(old) != (void *) old) return;
    size_t bytes = GC_size(old);
#ifdef GENG_GC_STRESS
    memset((void *) old, 0xA5, bytes);
#endif
    ORACLE(oracle_freed(old, 2));
    GC_free(old);
    outgrown_buffers++;
    outgrown_bytes += bytes;
}

/* D1056 (geng-lang m4-memory-proofs.md §MP12): the buffer an accumulator's
 * `_u` append outgrew, which the appends pass proved nothing else holds or
 * reads, given back under D1051's tests: old (a young one is the nursery's)
 * and the start of a block of Boehm's (a literal's bytes and a static empty
 * array are in none). A string's buffer is raw bytes. */
void geng_u_outgrown(void *block) {
    if (geng_young(block) || GC_base(block) != block) return;
    size_t bytes = GC_size(block);
#ifdef GENG_GC_STRESS
    /* Under the stress build, the block is filled before it is given back, so
     * that a read after a free the pass should not have made shows whether or
     * not the allocator hands the block out again. */
    memset(block, 0xA5, bytes);
#endif
    ORACLE(oracle_freed(block, 3));
    GC_free(block);
    appended_buffers++;
    appended_bytes += bytes;
}

/* The same for an array's block, which also must hold no pointers (an old one
 * of pointers may have remembered slots in it) and must be marked as an
 * accumulator's (geng-lang Dnene19): a right operand an `_u` append adopted is
 * not. */
void geng_u_outgrown_array(void *block) {
    geng_array *old = block;
    if (old->pointers != 0 || old->form != GENG_ARRAY_BUFFER_OWN) return;
    geng_u_outgrown(block);
}

/* D1031 (geng-lang m4-owned-pages.md): an owned value's block, which the drop
 * pass has proved nothing reads again, given back to Boehm, under
 * `geng_tr_drop`'s tests that hold whatever the proof is about: it is old,
 * since a young one is the nursery's, and the start of a block of Boehm's. It
 * holds no pointers, being RAW. The struct is then emptied, so that a second
 * drop does nothing and a read finds no bytes; the struct itself, 32 bytes,
 * is the collector's. */
static const uint8_t bo_none[1] = {0};

void geng_bo_drop(void *owned) {
    geng_bytes *o = owned;
    void *block = o->block;
    if (block == NULL || o->buffer != NULL || geng_young(block) || GC_base(block) != block) return;
    size_t bytes = GC_size(block);
    o->length = 0;
    o->data = (uint8_t *) bo_none;
    o->block = NULL;
#ifdef GENG_GC_STRESS
    memset(block, 0xA5, bytes);
#endif
    ORACLE(oracle_freed(block, 4));
    GC_free(block);
    dropped_owned++;
    dropped_owned_bytes += bytes;
}

void *geng_array_alloc_unset(int32_t length, size_t size, int atomic) {
    size_t bytes = sizeof(geng_array) + (size_t) length * size;
    geng_array *it = atomic ? geng_alloc_atomic(bytes, GENG_HEADER_ARRAY) : geng_alloc(bytes, GENG_HEADER_ARRAY);
    it->length = length;
    it->size = (uint16_t) size;
    it->pointers = (uint8_t) !atomic;
    it->form = GENG_ARRAY_EXACT;
    it->data = GENG_INLINE_ITEMS(it);
    return it;
}

void *geng_array_alloc(int32_t length, size_t size, int atomic) {
    geng_array *it = geng_array_alloc_unset(length, size, atomic);
    if (!atomic) memset(GENG_ITEMS(it), 0, (size_t) length * size);
    return it;
}

void *geng_slots_alloc(int32_t length) {
    geng_array *it = geng_array_alloc(length, sizeof(geng_slot), 0);
    it->pointers = 2;
    return it;
}

/* ENTRIES */

void geng_print_i32(int32_t value) {
    printf("%d\n", (int) value);
}

/* R5's layout -- a digit either side of the point -- and not yet its digits,
 * which are Ryu's (§NA16 step 5). `%.17g` round-trips and is not shortest. */
void geng_print_f64(double value) {
    char buffer[32];
    snprintf(buffer, sizeof buffer, "%.17g", value);
    if (strpbrk(buffer, ".eEn") == NULL) {
        printf("%s.0\n", buffer);
    } else {
        printf("%s\n", buffer);
    }
}

void geng_print_string(void *value) {
    geng_bytes *text = value;
    fwrite(text->data, 1, (size_t) text->length, stdout);
    fputc('\n', stdout);
}

