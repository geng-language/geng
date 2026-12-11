/* THE RETENTION ORACLE (geng-lang m3-remset.md §RS16): included by geng.c
 * when built with -DGENG_ORACLE and this directory on the include path, as
 *
 *     GENG_RUN_CFLAGS="-DGENG_ORACLE -I$PWD/bench/memory/oracle" \
 *         GENG_ORACLE=DIR ./harness/run.py -t geng-c ...
 *
 * and never otherwise; geng.c's ORACLE(...) hooks are nothing without it.
 *
 * At the end of each full collection's mark phase it traces the heap again,
 * precisely: from the program thread's stack and the statics, read as Boehm
 * reads them (any word that falls in an object keeps it), and then through
 * each object only by its header's pointers. A young object's header is
 * before it; an old object's, which Boehm's objects do not keep, is in a
 * side table this file keeps from every allocation in Boehm the runtime
 * makes. Then it compares:
 *
 *   under      an old object the trace reaches and Boehm did not mark: Boehm
 *              would free a live object, the crash direction.
 *   retained   an old object Boehm marked and the trace does not reach: kept
 *              by a word that is not a pointer, or is a dead object's.
 *   freed      an object an ownership proof gave back with GC_free, reached
 *              through a pointer field: a read after the free.
 *
 * and says, for what is retained, which words kept it: the first object of a
 * retained run is the one a word outside the run points at, and the rest is
 * charged to that word's kind.
 *
 * GENG_ORACLE=DIR writes DIR/oracle-PID.txt; GENG_ORACLE_EVERY=N (16) forces
 * a full collection at every Nth slow allocation, a chunk's worth of young
 * allocation or a large one. */

#include <fcntl.h>
#include <unistd.h>

/* --- the side table: an old object's header, by its address ------------ */

#define OT_ATOMIC 1
#define OT_FREED 2

typedef struct {
    uintptr_t at;
    geng_header h;
    uint32_t flags;
} ot_entry;

static struct {
    ot_entry *e;
    size_t cap, used;
} OT;

static inline size_t ot_hash(uintptr_t at, size_t cap) { return (size_t) (((at >> 4) * 0x9E3779B97F4A7C15ull) >> 20) & (cap - 1); }

static ot_entry *ot_find(uintptr_t at) {
    if (OT.cap == 0) return NULL;
    for (size_t i = ot_hash(at, OT.cap);; i = (i + 1) & (OT.cap - 1)) {
        if (OT.e[i].at == at) return &OT.e[i];
        if (OT.e[i].at == 0) return NULL;
    }
}

static void ot_put_into(ot_entry *table, size_t cap, ot_entry x) {
    for (size_t i = ot_hash(x.at, cap);; i = (i + 1) & (cap - 1)) {
        if (table[i].at == x.at || table[i].at == 0) {
            table[i] = x;
            return;
        }
    }
}

static void ot_grow(size_t cap) {
    ot_entry *table = calloc(cap, sizeof *table);
    if (table == NULL) geng_crash("oracle: out of memory");
    for (size_t i = 0; i < OT.cap; i++)
        if (OT.e[i].at) ot_put_into(table, cap, OT.e[i]);
    free(OT.e);
    OT.e = table;
    OT.cap = cap;
}

static void ot_put(uintptr_t at, geng_header h, uint32_t flags) {
    if (2 * (OT.used + 1) > OT.cap) ot_grow(OT.cap ? 2 * OT.cap : 1 << 16);
    ot_entry *found = ot_find(at);
    if (found) {
        found->h = h;
        found->flags = flags;
        return;
    }
    OT.used++;
    ot_put_into(OT.e, OT.cap, (ot_entry) {at, h, flags});
}

static int oracle_on;

static void oracle_old(void *it, geng_header h, int atomic) {
    if (!oracle_on || it == NULL) return;
    ot_put((uintptr_t) it, h, atomic || GENG_HEADER_KIND(h) == GENG_KIND_RAW ? OT_ATOMIC : 0);
}

/* `site`: 1 geng_tr_drop, 2 geng_tr_outgrown, 3 geng_u_outgrown, 4 geng_bo_drop */
static void oracle_freed(void *it, int site) {
    if (!oracle_on || it == NULL) return;
    void *base = GC_base(it);
    if (base == NULL) return;
    ot_entry *e = ot_find((uintptr_t) base);
    ot_put((uintptr_t) base, e ? e->h : 0, ((e ? e->flags : 0) & 3) | OT_FREED | (uint32_t) site << 4);
}

/* Whether Boehm reads an old object's words at all: not a pointer-free one's. */
static int boehm_reads(uintptr_t o) {
    size_t size;
    return GC_get_kind_and_size((void *) o, &size) != 0;
}

/* --- a set of addresses ---------------------------------------------------- */

typedef struct {
    uintptr_t *e;
    size_t cap, used;
} aset;

static int aset_has(const aset *s, uintptr_t at) {
    if (s->cap == 0) return 0;
    for (size_t i = ot_hash(at, s->cap);; i = (i + 1) & (s->cap - 1)) {
        if (s->e[i] == at) return 1;
        if (s->e[i] == 0) return 0;
    }
}

static int aset_add(aset *s, uintptr_t at);

static void aset_grow(aset *s) {
    aset t = {calloc(s->cap ? 2 * s->cap : 1 << 14, sizeof(uintptr_t)), s->cap ? 2 * s->cap : 1 << 14, 0};
    if (t.e == NULL) geng_crash("oracle: out of memory");
    for (size_t i = 0; i < s->cap; i++)
        if (s->e[i]) aset_add(&t, s->e[i]);
    free(s->e);
    *s = t;
}

/* Whether `at` was new. */
static int aset_add(aset *s, uintptr_t at) {
    if (2 * (s->used + 1) > s->cap) aset_grow(s);
    for (size_t i = ot_hash(at, s->cap);; i = (i + 1) & (s->cap - 1)) {
        if (s->e[i] == at) return 0;
        if (s->e[i] == 0) {
            s->e[i] = at;
            s->used++;
            return 1;
        }
    }
}

static void aset_free(aset *s) {
    free(s->e);
    *s = (aset) {0};
}

/* --- the nursery's objects, in address order ------------------------------ */

typedef struct {
    char *object;
    char *end;
    geng_header h;
} young_object;

static VECTOR(young_object) OR_Y;
static uint8_t *y_reached;

static void young_index(void) {
    OR_Y.count = 0;
    for (size_t k = 0; k < N.active; k++) {
        if (N.state[k] == CHUNK_FREE) continue;
        char *p = chunk_at(k), *end = p + CHUNK;
        char *limit = (geng_nursery_next != NULL && (char *) geng_nursery_limit == end) ? geng_nursery_next : end;
        while (p + 8 <= limit) {
            geng_header h = *(geng_header *) p;
            char *next = p + 8 + body_of(h, p + 8);
            if (next > limit) next = limit;
            if (GENG_HEADER_KIND(h) != GENG_KIND_FILLER) PUSH(OR_Y, ((young_object) {p + 8, next, h}));
            p = next;
        }
    }
    free(y_reached);
    y_reached = calloc(OR_Y.count + 1, 1);
}

/* The young object whose header or body `w` is in, or -1. */
static ptrdiff_t young_at(uintptr_t w) {
    size_t low = 0, high = OR_Y.count;
    while (low < high) {
        size_t mid = (low + high) / 2;
        if ((uintptr_t) OR_Y.items[mid].object - 8 <= w) low = mid + 1;
        else high = mid;
    }
    if (low == 0) return -1;
    young_object *o = &OR_Y.items[low - 1];
    return w < (uintptr_t) o->end ? (ptrdiff_t) (low - 1) : -1;
}

/* Whether `w` is in a chunk in use at all, a filler's or past the bump
 * pointer included. */
static int in_nursery(uintptr_t w) {
    if (w < geng_nursery_base || w >= geng_nursery_base + geng_nursery_span) return 0;
    return N.state[chunk_of((void *) w)] != CHUNK_FREE;
}

/* --- the trace ----------------------------------------------------------- */

/* What a reached object was reached from, for the report. */
enum { FROM_ROOT, FROM_YOUNG, FROM_OLD };

typedef struct {
    char *object;
    ptrdiff_t young; /* its index in OR_Y, or -1 for an old object */
} work;

static VECTOR(work) OR_W;
static aset reached_old;

static struct {
    unsigned long long under, under_bytes, freed, bad_young, filler_ptr, unknown, unknown_bytes, disagree;
    char example[4][200];
    int examples;
} OR_T;

static void note(const char *fmt, unsigned long long a, unsigned long long b, unsigned long long c) {
    if (OR_T.examples >= 4) return;
    snprintf(OR_T.example[OR_T.examples++], sizeof OR_T.example[0], fmt, a, b, c);
}

/* The offset of the field being followed, where it is known: a bytes' */
static size_t oracle_field = (size_t) -1;

static const char *const from_name[] = {"a root", "a young object", "an old object"};

static void reach_old(void *base, int precise, int from, geng_header from_h) {
    if (!aset_add(&reached_old, (uintptr_t) base)) return;
    if (!GC_is_marked(base)) {
        ot_entry *e = ot_find((uintptr_t) base);
        OR_T.under++;
        OR_T.under_bytes += GC_size(base);
        if (OR_T.examples < 4)
            snprintf(OR_T.example[OR_T.examples++], sizeof OR_T.example[0], "under: %p, %zu bytes, header %#llx, reached %s from %s, header %#llx", base, GC_size(base),
                     (unsigned long long) (e ? e->h : 0), precise ? "by a pointer field" : "by a word", from_name[from], (unsigned long long) from_h);
    }
    if (precise) {
        ot_entry *e = ot_find((uintptr_t) base);
        if (e && (e->flags & OT_FREED)) {
            OR_T.freed++;
            if (OR_T.examples < 4)
                snprintf(OR_T.example[OR_T.examples++], sizeof OR_T.example[0], "freed by site %u: %p, reached by the field at +%zu of a %s object whose header is %#llx",
                         e->flags >> 4, base, oracle_field, from == FROM_YOUNG ? "young" : "old", (unsigned long long) from_h);
        }
    }
    PUSH(OR_W, ((work) {base, -1}));
}

/* A word read as Boehm reads a root's: anything in an object keeps it. */
static void conservative_root(uintptr_t w) {
    if (in_nursery(w)) {
        ptrdiff_t i = young_at(w);
        if (i >= 0 && !y_reached[i]) {
            y_reached[i] = 1;
            PUSH(OR_W, ((work) {OR_Y.items[i].object, i}));
        }
        return;
    }
    void *base = GC_base((void *) w);
    if (base) reach_old(base, 0, FROM_ROOT, 0);
}

/* A word read as Boehm reads a heap object's: in the first 4 KB of one. */
static void conservative_heap(uintptr_t w) {
    if (in_nursery(w)) {
        conservative_root(w);
        return;
    }
    void *base = GC_base((void *) w);
    if (base && w - (uintptr_t) base < GENG_DISPLACEMENTS) reach_old(base, 0, FROM_OLD, 0);
}

static void precise(void *p, int from, geng_header from_h) {
    uintptr_t w = (uintptr_t) p;
    if (w == 0) return;
    if (w >= geng_nursery_base && w < geng_nursery_base + geng_nursery_span) {
        if (N.state[chunk_of(p)] == CHUNK_FREE) {
            OR_T.bad_young++;
            note("a pointer field (header %#llx) into a free chunk: %#llx (%llu)", (unsigned long long) from_h, (unsigned long long) w, 0ull);
            return;
        }
        ptrdiff_t i = young_at(w);
        if (i < 0 || OR_Y.items[i].object != p) {
            /* into a filler, past the bump pointer, or into an object's middle */
            if (i < 0) OR_T.filler_ptr++;
            else OR_T.bad_young++;
            note("a pointer field (header %#llx) to %#llx, not a young object's start (%llu: 0 dead space, 1 middle)", (unsigned long long) from_h, (unsigned long long) w,
                 (unsigned long long) (i >= 0));
            return;
        }
        geng_header h = OR_Y.items[i].h;
        if (GENG_HEADER_KIND(h) == GENG_KIND_FORWARDED) {
            precise((void *) (uintptr_t) (h & ~(geng_header) 7), from, from_h);
            return;
        }
        if (!y_reached[i]) {
            y_reached[i] = 1;
            PUSH(OR_W, ((work) {OR_Y.items[i].object, i}));
        }
        return;
    }
    void *base = GC_base(p);
    if (base) reach_old(base, 1, from, from_h);
}

/* Every pointer of `object`, which `h` describes and `bytes` bounds. */
static void scan_precise(char *object, geng_header h, size_t bytes, int from) {
    switch (GENG_HEADER_KIND(h)) {
    case GENG_KIND_WORDS: {
        void **w = (void **) object;
        for (uint64_t map = h >> 16; map != 0; map &= map - 1) precise(w[__builtin_ctzll(map)], from, h);
        break;
    }
    case GENG_KIND_LAYOUT: {
        const uint32_t *table = (const uint32_t *) (uintptr_t) (h & ~(geng_header) 7);
        for (uint32_t i = 0; i < table[1]; i++) {
            uint32_t at = table[2 + i];
            if (at & 4) continue; /* into what the field before points at */
            if (at & 1) {
                geng_slot *slot = (geng_slot *) (object + (at & ~(uint32_t) 1));
                if (slot->shape == GENG_P) precise(slot->v.p, from, h);
            } else {
                precise(*(void **) (object + at), from, h);
            }
        }
        break;
    }
    case GENG_KIND_ARRAY: {
        geng_array *a = (geng_array *) object;
        if (a->form == GENG_ARRAY_VIEW) {
            precise(((geng_array_view *) a)->block, from, h);
            break;
        }
        int32_t lo = 0, hi = a->length;
        if (GENG_IS_BUFFER(a->form)) {
            lo = ((geng_array_buffer *) a)->front;
            hi = ((geng_array_buffer *) a)->used;
        }
        if (a->pointers == 1)
            for (int32_t k = lo; k < hi; k++) precise(((void **) GENG_ITEMS(a))[k], from, h);
        else if (a->pointers == 2)
            for (int32_t k = lo; k < hi; k++) {
                geng_slot *s = &((geng_slot *) GENG_ITEMS(a))[k];
                if (s->shape == GENG_P) precise(s->v.p, from, h);
            }
        break;
    }
    case GENG_KIND_BYTES: {
        geng_bytes *b = (geng_bytes *) object;
        oracle_field = 16;
        precise(b->buffer, from, h);
        oracle_field = 24;
        precise(b->block, from, h);
        oracle_field = (size_t) -1;
        break;
    }
    case GENG_KIND_RAW: break;
    default:
        /* ANY, or what the table does not know: every word, as Boehm does */
        for (size_t k = 0; k + 8 <= bytes; k += 8) conservative_heap(*(uintptr_t *) (object + k));
    }
}

/* Whether word `k` of `object` is a pointer derived from another field:
 * where items or bytes are, which the trace does not follow. */
static int is_derived_word(char *object, geng_header h, size_t k) {
    switch (GENG_HEADER_KIND(h)) {
    case GENG_KIND_ARRAY:
    case GENG_KIND_BYTES: return k == 8;
    case GENG_KIND_LAYOUT: {
        const uint32_t *table = (const uint32_t *) (uintptr_t) (h & ~(geng_header) 7);
        for (uint32_t i = 0; i < table[1]; i++)
            if ((table[2 + i] & 4) && (table[2 + i] & ~(uint32_t) 7) == k) return 1;
        return 0;
    }
    default: (void) object; return 0;
    }
}

/* Whether word `k` (a byte offset) of `object` is one its header names. */
static int is_pointer_word(char *object, geng_header h, size_t k) {
    switch (GENG_HEADER_KIND(h)) {
    case GENG_KIND_WORDS: return k / 8 < GENG_HEADER_MAP && (h >> (16 + k / 8) & 1);
    case GENG_KIND_LAYOUT: {
        const uint32_t *table = (const uint32_t *) (uintptr_t) (h & ~(geng_header) 7);
        for (uint32_t i = 0; i < table[1]; i++)
            if ((table[2 + i] & ~(uint32_t) 7) == k) return 1;
        return 0;
    }
    case GENG_KIND_ARRAY: {
        geng_array *a = (geng_array *) object;
        if (a->form == GENG_ARRAY_VIEW) return k == 16;
        if (k == 8) return 1;
        int32_t lo = 0, hi = a->length;
        size_t first = sizeof(geng_array);
        if (GENG_IS_BUFFER(a->form)) {
            lo = ((geng_array_buffer *) a)->front;
            hi = ((geng_array_buffer *) a)->used;
            first = sizeof(geng_array_buffer);
        }
        if (a->pointers == 0 || k < first || a->size == 0) return 0;
        size_t item = (k - first) / a->size;
        return (int64_t) item >= lo && (int64_t) item < hi;
    }
    case GENG_KIND_BYTES: return k >= 8 && k <= 24;
    default: return 0;
    }
}

/* --- what is retained, and by what ----------------------------------------- */

enum {
    /* the nursery's lists, roots until the next minor: */
    BY_SLOTS,       /* `slots`, `slots_next`: old objects the barrier remembered a slot of */
    BY_LISTS,       /* `remembered`: old objects allocated old, or remembered whole */
    BY_COPIED,      /* `copied`: a minor's copies, at a collection inside it */
    BY_DEAD_YOUNG,  /* a young object the trace does not reach */
    BY_YOUNG_WORD,  /* a reached young object's word that is not a pointer */
    BY_FORWARDED,   /* a forwarded young object's leftover words */
    BY_OLD_WORD,    /* a reached old object's word that is not a pointer */
    BY_OLD_SLACK,   /* a reached old object's words past its body: Boehm's rounding */
    BY_DERIVED,     /* a reached object's derived pointer: an array's or a
                       bytes' `data`, a layout's pointer into the items of the
                       field before it; one past the end of what it is into
                       is the next object, since D521 adds Boehm no end byte */
    BY_UNKNOWN,     /* an old object the side table does not know */
    BY_BELOW,       /* a stack word below the frame marking began in, as
                       Boehm read it when it pushed the stacks (§RS20) */
    BY_NOTHING,     /* no word this file reads: another root */
    BY_KINDS
};
static const char *const by_name[BY_KINDS] = {"slots", "remembered", "copied", "dead-young", "young-word", "forwarded", "old-word", "old-slack", "derived", "unknown", "below-stack", "unrooted"};

typedef struct {
    uintptr_t base;
    size_t bytes;
} marked_object;

static VECTOR(marked_object) OR_M;

static void GC_CALLBACK on_marked(void *obj, size_t bytes, void *data) {
    (void) data;
    PUSH(OR_M, ((marked_object) {(uintptr_t) obj, bytes}));
}

static aset retained;
static aset charged;
static VECTOR(uintptr_t) OR_Q;
static unsigned long long by_objects[BY_KINDS], by_bytes[BY_KINDS], by_words[BY_KINDS];
/* For each kind, the word that kept the most: its holder's header, its
 * offset, and the bytes. */
static struct {
    geng_header h;
    size_t at;
    unsigned long long bytes;
    int form;
} by_most[BY_KINDS];
static geng_header charging_h;
static size_t charging_at;
static int charging_form;

static void charge(uintptr_t w, int by) {
    if (in_nursery(w)) return;
    void *base = GC_base((void *) w);
    if (base == NULL || w - (uintptr_t) base >= GENG_DISPLACEMENTS || !aset_has(&retained, (uintptr_t) base)) return;
    by_words[by]++;
    if (!aset_add(&charged, (uintptr_t) base)) return;
    PUSH(OR_Q, (uintptr_t) base);
    unsigned long long before = by_bytes[by];
    while (OR_Q.count) {
        uintptr_t o = OR_Q.items[--OR_Q.count];
        by_objects[by]++;
        by_bytes[by] += GC_size((void *) o);
        if (!boehm_reads(o)) continue;
        size_t size = GC_size((void *) o);
        for (size_t k = 0; k + 8 <= size; k += 8) {
            uintptr_t v = *(uintptr_t *) (o + k);
            if (in_nursery(v)) continue;
            void *b = GC_base((void *) v);
            if (b && v - (uintptr_t) b < GENG_DISPLACEMENTS && aset_has(&retained, (uintptr_t) b) && aset_add(&charged, (uintptr_t) b)) PUSH(OR_Q, (uintptr_t) b);
        }
    }
    if (by_bytes[by] - before > by_most[by].bytes) by_most[by] = (__typeof__(by_most[0])) {charging_h, charging_at, by_bytes[by] - before, charging_form};
}

static void charge_range(const void *from, const void *to, int by) {
    if (from == NULL) return;
    for (const uintptr_t *p = from; (const void *) (p + 1) <= to; p++) {
        charging_at = (size_t) ((const char *) p - (const char *) from);
        charge(*p, by);
    }
}

static FILE *oracle_out;

/* --- where an unrooted object is held: every word of the process ---------- */

static int probed;
static uintptr_t oracle_mark_sp;

/* The stack below the frame marking began in, as Boehm read it: copied when
 * it pushes the stacks, from the frame that calls it, before its marking
 * writes there (§RS20). Charged as BY_BELOW. */
static uintptr_t *below_read;
static size_t below_count, below_cap;

static void oracle_stack_read(const char *from) {
    uintptr_t lo = ((uintptr_t) from + 7) & ~(uintptr_t) 7;
    below_count = 0;
    if (oracle_mark_sp == 0 || lo >= oracle_mark_sp || oracle_mark_sp - lo > ((uintptr_t) 1 << 24)) return;
    size_t n = (oracle_mark_sp - lo) / sizeof(uintptr_t);
    if (n > below_cap) {
        below_cap = n * 2;
        below_read = realloc(below_read, below_cap * sizeof *below_read);
        if (below_read == NULL) abort();
    }
    memcpy(below_read, (const void *) lo, n * sizeof(uintptr_t));
    below_count = n;
}

/* Whether `a` is in one of the oracle's own tables, which hold every
 * address it has seen. */
static int oracle_own(uintptr_t a) {
#define IN(p, n) ((p) != NULL && a >= (uintptr_t) (p) && a < (uintptr_t) (p) + (n))
    return IN(OR_W.items, OR_W.capacity * sizeof *OR_W.items) || IN(OR_M.items, OR_M.capacity * sizeof *OR_M.items) ||
           IN(OR_Q.items, OR_Q.capacity * sizeof *OR_Q.items) || IN(OR_Y.items, OR_Y.capacity * sizeof *OR_Y.items) || IN(OT.e, OT.cap * sizeof *OT.e) ||
           IN(reached_old.e, reached_old.cap * sizeof(uintptr_t)) || IN(retained.e, retained.cap * sizeof(uintptr_t)) ||
           IN(charged.e, charged.cap * sizeof(uintptr_t));
#undef IN
}

/* The unrooted objects no other unrooted one points at, and then every word
 * of the process that points at one of them, but the oracle's own tables
 * and the stack below where marking began (its frames), read once through
 * /proc/self/mem. */
static void probe_unrooted(void) {
    probed = 1;
    aset unrooted = {0}, pointed = {0}, heads = {0};
    uintptr_t low = UINTPTR_MAX, high = 0;
    for (size_t i = 0; i < retained.cap; i++) {
        uintptr_t o = retained.e[i];
        if (o == 0 || aset_has(&charged, o)) continue;
        aset_add(&unrooted, o);
    }
    for (size_t i = 0; i < unrooted.cap; i++) {
        uintptr_t o = unrooted.e[i];
        if (o == 0 || !boehm_reads(o)) continue;
        size_t size = GC_size((void *) o);
        for (size_t k = 0; k + 8 <= size; k += 8) {
            uintptr_t v = *(uintptr_t *) (o + k);
            if (in_nursery(v)) continue;
            void *b = GC_base((void *) v);
            if (b && (uintptr_t) b != o && v - (uintptr_t) b < GENG_DISPLACEMENTS && aset_has(&unrooted, (uintptr_t) b)) aset_add(&pointed, (uintptr_t) b);
        }
    }
    unsigned long long head_bytes = 0;
    for (size_t i = 0; i < unrooted.cap; i++) {
        uintptr_t o = unrooted.e[i];
        if (o == 0 || aset_has(&pointed, o)) continue;
        aset_add(&heads, o);
        head_bytes += GC_size((void *) o);
        if (o < low) low = o;
        if (o + GC_size((void *) o) > high) high = o + GC_size((void *) o);
    }
    fprintf(oracle_out, "  probe: %zu unrooted objects, %zu of them heads (%llu bytes); held by:\n", unrooted.used, heads.used, head_bytes);
    int mem = open("/proc/self/mem", O_RDONLY);
    FILE *maps = fopen("/proc/self/maps", "r");
    static uintptr_t buf[8192];
    int hits = 0;
    char line[512];
    while (mem >= 0 && maps && fgets(line, sizeof line, maps)) {
        unsigned long lo, hi;
        char perms[8];
        if (sscanf(line, "%lx-%lx %7s", &lo, &hi, perms) != 3 || perms[0] != 'r' || perms[1] != 'w') continue;
        if (lo >= geng_nursery_base && hi <= geng_nursery_base + geng_nursery_span) continue;
        line[strcspn(line, "\n")] = 0;
        for (uintptr_t block = lo; block < hi; block += sizeof buf) {
            size_t want = hi - block < sizeof buf ? hi - block : sizeof buf;
            ssize_t got = pread(mem, buf, want, (off_t) block);
            if (got <= 0) continue;
            for (size_t k = 0; k < (size_t) got / 8; k++) {
                uintptr_t a = block + 8 * k, v = buf[k];
                if (v < low || v >= high || oracle_own(a)) continue;
                if (a < oracle_mark_sp && a + ((uintptr_t) 1 << 30) > (uintptr_t) N.stack_high) continue;
                void *b = GC_base((void *) v);
                if (b == NULL || !aset_has(&heads, (uintptr_t) b)) continue;
                void *in = GC_base((void *) a);
                if (in && aset_has(&unrooted, (uintptr_t) in)) continue;
                if (in && hits < 12) {
                    ot_entry *e = ot_find((uintptr_t) in);
                    size_t ksize;
                    int kind = GC_get_kind_and_size(in, &ksize);
                    fprintf(oracle_out, "  probe holder: %p, %zu bytes, Boehm kind %d, table header %#llx flags %#x; its words:", in, GC_size(in), kind,
                            (unsigned long long) (e ? e->h : 0), e ? e->flags : 0);
                    for (size_t w = 0; w < GC_size(in) / 8 && w < 8; w++) fprintf(oracle_out, " %#lx", (unsigned long) ((uintptr_t *) in)[w]);
                    fputc('\n', oracle_out);
                }
                if (hits++ < 12)
                    fprintf(oracle_out, "  probe hit: %p (+%ld) by the word at %#lx, +%#lx into %s; in a Boehm object %p (%s)\n", b, (long) (v - (uintptr_t) b), (unsigned long) a,
                            (unsigned long) (a - lo), line, in,
                            in == NULL ? "none" : aset_has(&retained, (uintptr_t) in) ? "retained" : aset_has(&reached_old, (uintptr_t) in) ? "reached" : GC_is_marked(in) ? "marked" : "unmarked");
            }
        }
    }
    fprintf(oracle_out, "  probe: %d words in all\n", hits);
    if (maps) fclose(maps);
    if (mem >= 0) close(mem);
    aset_free(&unrooted);
    aset_free(&pointed);
    aset_free(&heads);
}

/* --- one run --------------------------------------------------------------- */

static unsigned long oracle_runs, oracle_skipped, oracle_every = 16, oracle_ticks;
static int oracle_in_minor;

static void oracle_run(void) {
    /* The stack above the frame the mark phase began in: below it are
     * Boehm's own frames, written while it marked, which it never read as
     * roots. */
    uintptr_t sp = oracle_mark_sp;
    /* not on the program thread's stack (its 1 GiB): another thread's collection */
    if (N.stack_high == NULL || sp == 0 || sp > (uintptr_t) N.stack_high || (uintptr_t) N.stack_high - sp > ((uintptr_t) 1 << 30)) {
        oracle_skipped++;
        return;
    }
    oracle_runs++;
    memset(&OR_T, 0, sizeof OR_T);
    young_index();
    aset_free(&reached_old);
    OR_W.count = 0;

    /* the roots, as Boehm reads them */
    for (uintptr_t *p = (uintptr_t *) (sp & ~(uintptr_t) 7); (char *) p < N.stack_high; p++) conservative_root(*p);
    for (size_t r = 0; r < N.statics.count; r += 2)
        for (uintptr_t *p = (uintptr_t *) N.statics.items[r]; (uintptr_t) (p + 1) <= N.statics.items[r + 1]; p++) conservative_root(*p);
    for (void **c = __start_geng_cafs; c < __stop_geng_cafs; c++) conservative_root((uintptr_t) *c);

    while (OR_W.count) {
        work x = OR_W.items[--OR_W.count];
        if (x.young >= 0) {
            geng_header h = OR_Y.items[x.young].h;
            if (GENG_HEADER_KIND(h) == GENG_KIND_FORWARDED) {
                precise((void *) (uintptr_t) (h & ~(geng_header) 7), FROM_YOUNG, h);
                continue;
            }
            scan_precise(x.object, h, (size_t) (OR_Y.items[x.young].end - x.object), FROM_YOUNG);
            continue;
        }
        size_t size = GC_size(x.object);
        ot_entry *e = ot_find((uintptr_t) x.object);
        if (!boehm_reads((uintptr_t) x.object)) {
            /* the table says it holds pointers, Boehm's kind says not */
            if (e && !(e->flags & (OT_ATOMIC | OT_FREED))) OR_T.disagree++;
            continue;
        }
        if (e == NULL || (e->flags & OT_FREED)) {
            OR_T.unknown++;
            OR_T.unknown_bytes += size;
            for (size_t k = 0; k + 8 <= size; k += 8) conservative_heap(*(uintptr_t *) (x.object + k));
        } else if (!(e->flags & OT_ATOMIC)) {
            scan_precise(x.object, e->h, size, FROM_OLD);
        }
    }

    /* the other: marked and not reached */
    OR_M.count = 0;
    GC_enumerate_reachable_objects_inner(on_marked, NULL);
    unsigned long long marked_bytes = 0, kept_bytes = 0, kept = 0;
    aset_free(&retained);
    aset_free(&charged);
    for (size_t i = 0; i < OR_M.count; i++) {
        marked_bytes += OR_M.items[i].bytes;
        if (!aset_has(&reached_old, OR_M.items[i].base)) {
            aset_add(&retained, OR_M.items[i].base);
            kept++;
            kept_bytes += OR_M.items[i].bytes;
        }
    }
    memset(by_objects, 0, sizeof by_objects);
    memset(by_bytes, 0, sizeof by_bytes);
    memset(by_words, 0, sizeof by_words);
    memset(by_most, 0, sizeof by_most);
    if (kept) {
        /* the nursery's lists, which Boehm is given as roots */
        charging_h = 0;
        charging_form = -1;
#ifndef GENG_PROTO_F4 /* which does not give Boehm these */
        charge_range(N.slots.items, N.slots.items + N.slots.count, BY_SLOTS);
        charge_range(N.slots_next.items, N.slots_next.items + N.slots_next.count, BY_SLOTS);
        charge_range(N.remembered.items, N.remembered.items + N.remembered.count, BY_LISTS);
#endif
        charge_range(N.copied.items, N.copied.items + N.copied.count, BY_COPIED);
        /* the chunks' objects, as much of each as push_chunk_objects gives
         * Boehm (young_read) */
        for (size_t i = 0; i < OR_Y.count; i++) {
            young_object *o = &OR_Y.items[i];
            int by = !y_reached[i] ? BY_DEAD_YOUNG : GENG_HEADER_KIND(o->h) == GENG_KIND_FORWARDED ? BY_FORWARDED : BY_YOUNG_WORD;
            charging_h = o->h;
            charging_form = GENG_HEADER_KIND(o->h) == GENG_KIND_ARRAY ? ((geng_array *) o->object)->form : -1;
            char *from, *to;
            char *read = young_read(o->object - 8, o->end, &from, &to);
            charge_range(o->object - 8, read, by);
            if (from < to) charge_range(from, to, by);
        }
        /* the reached old objects Boehm scans whole */
        for (size_t i = 0; i < reached_old.cap; i++) {
            uintptr_t o = reached_old.e[i];
            if (o == 0) continue;
            ot_entry *e = ot_find(o);
            size_t size = GC_size((void *) o);
            if (!boehm_reads(o)) continue;
            charging_h = e ? e->h : 0;
            charging_form = e && GENG_HEADER_KIND(e->h) == GENG_KIND_ARRAY ? ((geng_array *) o)->form : -1;
            if (e == NULL || (e->flags & OT_FREED)) {
                charge_range((void *) o, (void *) (o + size), BY_UNKNOWN);
                continue;
            }
            if (e->flags & OT_ATOMIC) continue;
            size_t body = body_of(e->h, (char *) o);
            if (GENG_HEADER_KIND(e->h) == GENG_KIND_ANY) body = size;
            for (size_t k = 0; k + 8 <= size; k += 8) {
                int derived = k < body && is_derived_word((char *) o, e->h, k);
                if (k < body && !derived && is_pointer_word((char *) o, e->h, k)) continue;
                charging_at = k;
                charge(*(uintptr_t *) (o + k), derived ? BY_DERIVED : k < body ? BY_OLD_WORD : BY_OLD_SLACK);
            }
        }
        /* the stack below where marking began, as Boehm read it when it
         * pushed the stacks: from deeper than the oracle reads */
        charging_h = 0;
        charging_form = -1;
        if (below_count) charge_range(below_read, below_read + below_count, BY_BELOW);
        for (size_t i = 0; i < retained.cap; i++) {
            uintptr_t o = retained.e[i];
            if (o == 0 || aset_has(&charged, o)) continue;
            by_objects[BY_NOTHING]++;
            by_bytes[BY_NOTHING] += GC_size((void *) o);

        }
    }

    if (!probed && by_bytes[BY_NOTHING] > (1u << 20)) probe_unrooted();
    fprintf(oracle_out, "gc %lu minor %d young %zu marked %zu %llu reached %zu retained %llu %llu under %llu %llu freed %llu filler-ptr %llu bad-young %llu unknown %llu %llu disagree %llu",
            (unsigned long) GC_get_gc_no(), oracle_in_minor, OR_Y.count, OR_M.count, marked_bytes, reached_old.used, kept, kept_bytes, OR_T.under, OR_T.under_bytes, OR_T.freed, OR_T.filler_ptr,
            OR_T.bad_young, OR_T.unknown, OR_T.unknown_bytes, OR_T.disagree);
    for (int b = 0; b < BY_KINDS; b++)
        if (by_objects[b] || by_words[b]) fprintf(oracle_out, " %s %llu/%llu/%llu", by_name[b], by_objects[b], by_bytes[b], by_words[b]);
    fputc('\n', oracle_out);
    for (int b = 0; b < BY_KINDS; b++)
        if (by_most[b].bytes && b != BY_DEAD_YOUNG && b != BY_LISTS)
            fprintf(oracle_out, "  most by %s: %llu bytes from the word at +%zu of an object whose header is %#llx (array form %d)\n", by_name[b], by_most[b].bytes, by_most[b].at,
                    (unsigned long long) by_most[b].h, by_most[b].form);
    for (int i = 0; i < OR_T.examples; i++) fprintf(oracle_out, "  %s\n", OR_T.example[i]);
    fflush(oracle_out);

    /* What this collection frees leaves the table: its address may next be
     * an object the runtime does not see allocated, a free list's, whose
     * words a stale header would misread. A freed block's mark stays. */
    ot_entry *table = calloc(OT.cap, sizeof *table);
    if (table == NULL) geng_crash("oracle: out of memory");
    size_t used = 0;
    for (size_t i = 0; i < OT.cap; i++) {
        ot_entry x = OT.e[i];
        if (x.at == 0 || !((x.flags & OT_FREED) || GC_is_marked((void *) x.at))) continue;
        ot_put_into(table, OT.cap, x);
        used++;
    }
    free(OT.e);
    OT.e = table;
    OT.used = used;
}

static GC_on_collection_event_proc oracle_before;

static void oracle_event(GC_EventType event) {
    if (oracle_before) oracle_before(event);
    if (event == GC_EVENT_MARK_START) oracle_mark_sp = (uintptr_t) __builtin_frame_address(0);
    if (event == GC_EVENT_MARK_END) oracle_run();
}

static void oracle_tick(void) {
    if (oracle_on && ++oracle_ticks % oracle_every == 0) GC_gcollect();
}

static void oracle_minor(int in) { oracle_in_minor = in; }

static void oracle_exit(void) {
    if (oracle_out == NULL) return;
    fprintf(oracle_out, "end runs %lu skipped %lu\n", oracle_runs, oracle_skipped);
    fclose(oracle_out);
    oracle_out = NULL;
}

static void oracle_start(void) {
    const char *dir = getenv("GENG_ORACLE");
    if (dir == NULL) return;
    const char *every = getenv("GENG_ORACLE_EVERY");
    if (every) oracle_every = strtoul(every, NULL, 10) ? strtoul(every, NULL, 10) : 16;
    char path[4096], exe[2048];
    snprintf(path, sizeof path, "%s/oracle-%d.txt", dir, (int) getpid());
    oracle_out = fopen(path, "w");
    if (oracle_out == NULL) return;
    ssize_t n = readlink("/proc/self/exe", exe, sizeof exe - 1);
    exe[n > 0 ? n : 0] = 0;
    /* the corpus case, which a survey run of harness/run.py names */
    const char *named = getenv("GENG_ORACLE_CASE");
    fprintf(oracle_out, "exe %s\n", named ? named : exe);
    oracle_on = 1;
    oracle_before = GC_get_on_collection_event();
    GC_set_on_collection_event(oracle_event);
    atexit(oracle_exit);
}
