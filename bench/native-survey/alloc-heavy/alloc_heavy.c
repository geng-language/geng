/* An allocation-heavy program shaped like what Core.Low / Generate.LowC emit
 * (docs/m1a-c-spike.md; compare .spike-work/out/custom-types/spike.c):
 *
 *   - a custom type with a field is a pointer to { int32_t tag; union payload }
 *   - every allocation goes through geng_alloc (X8), one geng_new_* per ctor
 *   - a closure is { void *code; env[] } in one allocation
 *   - a self tail call is a loop (D82's join point is a goto)
 *
 * Workloads (argv[1]):
 *   list     build a 10M-cell List Int, fold it, drop it; 10 rounds.
 *            Cells hold a pointer, so they are scanned.
 *   tree     build a complete binary tree of depth 22 (4.2M Node + 4.2M Leaf
 *            allocations; Leaf is a nullary ctor of a mixed type and Low
 *            allocates it, as custom-types' geng_new_geng_d0_0 does), fold it,
 *            drop it; 5 rounds. Non-tail recursive, depth 22.
 *   closures map a closure over 0..10M-1 where each element makes a fresh
 *            closure { code, env{int32 k} } and calls it; 10 rounds. The
 *            closure's env holds no heap pointer and `code` points at text,
 *            so it is a pointer-free object (atomic candidate).
 *   records  a 10M-cell list whose heads are boxed records { x; y } (a
 *            pointer-free object, as records' geng_r0 is); fold; 10 rounds.
 *   retain   build a 10M-cell list and keep it live while building 9 more
 *            short-lived ones: a large live heap the collector must trace
 *            repeatedly.
 *
 * geng_alloc / geng_alloc_atomic come from ../spike-boehm/alloc_variants.c.
 */
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#ifndef GENG_ALLOC_BUMP
#define GC_THREADS
#include <gc.h>
#endif

void geng_heap_init(void);
void *geng_alloc(size_t bytes);
void *geng_alloc_atomic(size_t bytes);

_Noreturn void geng_crash(const char *message) {
    fprintf(stderr, "geng: %s\n", message);
    exit(1);
}

/* type List a = Nil | Cons a (List a) -- at Int
 *
 * Low's layout puts the payload union after the tag, and the union is
 * pointer-aligned, so a Cons is 4 + 4 padding + 16 = 24 bytes, which Boehm's
 * 16-byte granules round to 32. -DGENG_LAYOUT_PACKED is the alternative that
 * puts a leading 4-byte field in the tag's padding: 16 bytes. */
#ifdef GENG_LAYOUT_PACKED
struct geng_list { int32_t tag; int32_t c1_f0; struct geng_list *c1_f1; };
#define L_F0(l) ((l)->c1_f0)
#define L_F1(l) ((l)->c1_f1)
#define GENG_NIL_INIT { 0, 0, 0 }
#else
struct geng_list {
    int32_t tag;
    union { struct { int32_t f0; struct geng_list *f1; } c1; } payload;
};
#define L_F0(l) ((l)->payload.c1.f0)
#define L_F1(l) ((l)->payload.c1.f1)
#define GENG_NIL_INIT { 0, {{0, 0}} }
#endif
/* Nil is a static here, not an allocation, so the list workloads count cells. */
static struct geng_list geng_list_nil = GENG_NIL_INIT;

__attribute__((noinline)) static struct geng_list *geng_new_cons(int32_t h, struct geng_list *t) {
    struct geng_list *it = geng_alloc(sizeof *it);
    it->tag = 1; L_F0(it) = h; L_F1(it) = t;
    return it;
}

/* type Tree = Leaf | Node Tree Int Tree */
struct geng_tree {
    int32_t tag;
    union { struct { struct geng_tree *f0; int32_t f1; struct geng_tree *f2; } c1; } payload;
};
__attribute__((noinline)) static struct geng_tree *geng_new_leaf(void) {
    struct geng_tree *it = geng_alloc(sizeof *it);
    it->tag = 0;
    return it;
}
__attribute__((noinline)) static struct geng_tree *geng_new_node(struct geng_tree *l, int32_t v, struct geng_tree *r) {
    struct geng_tree *it = geng_alloc(sizeof *it);
    it->tag = 1; it->payload.c1.f0 = l; it->payload.c1.f1 = v; it->payload.c1.f2 = r;
    return it;
}

/* { x : Int, y : Int } */
struct geng_r0 { int32_t f_x; int32_t f_y; };
__attribute__((noinline)) static struct geng_r0 *geng_new_r0(int32_t x, int32_t y, int atomic) {
    struct geng_r0 *it = atomic ? geng_alloc_atomic(sizeof *it) : geng_alloc(sizeof *it);
    it->f_x = x; it->f_y = y;
    return it;
}
/* List { x, y } */
struct geng_rlist {
    int32_t tag;
    union { struct { struct geng_r0 *f0; struct geng_rlist *f1; } c1; } payload;
};
__attribute__((noinline)) static struct geng_rlist *geng_new_rcons(struct geng_r0 *h, struct geng_rlist *t) {
    struct geng_rlist *it = geng_alloc(sizeof *it);
    it->tag = 1; it->payload.c1.f0 = h; it->payload.c1.f1 = t;
    return it;
}

typedef struct geng_closure { void *code; char env[]; } geng_closure;
struct geng_env_lam0 { int32_t v_k; };
static int32_t geng_lam0(geng_closure *self, int32_t x) {
    struct geng_env_lam0 *e = (struct geng_env_lam0 *) self->env;
    return (int32_t) ((uint32_t) x * 3u + (uint32_t) e->v_k);
}
__attribute__((noinline)) static geng_closure *geng_mk_lam0(int32_t k, int atomic) {
    size_t n = sizeof(geng_closure) + sizeof(struct geng_env_lam0);
    geng_closure *it = atomic ? geng_alloc_atomic(n) : geng_alloc(n);
    it->code = (void *) geng_lam0;
    ((struct geng_env_lam0 *) it->env)->v_k = k;
    return it;
}

static struct geng_list *build_list(int32_t n) {
    struct geng_list *acc = &geng_list_nil;
    for (int32_t i = n; i > 0; i--) acc = geng_new_cons(i, acc);
    return acc;
}
static int64_t sum_list(struct geng_list *l) {
    int64_t s = 0;
    while (l->tag == 1) { s += L_F0(l); l = L_F1(l); }
    return s;
}
static struct geng_tree *build_tree(int depth, int32_t v) {
    if (depth == 0) return geng_new_leaf();
    struct geng_tree *l = build_tree(depth - 1, v * 2);
    struct geng_tree *r = build_tree(depth - 1, v * 2 + 1);
    return geng_new_node(l, v, r);
}
static int64_t sum_tree(struct geng_tree *t) {
    if (t->tag == 0) return 0;
    return sum_tree(t->payload.c1.f0) + t->payload.c1.f1 + sum_tree(t->payload.c1.f2);
}

static double now(void) {
    struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

unsigned long long geng_alloc_counter(void);
unsigned long long geng_alloc_byte_counter(void);

int main(int argc, char **argv) {
    const char *w = argc > 1 ? argv[1] : "list";
    int atomic = getenv("GENG_ATOMIC") != NULL; /* only meaningful with -DGENG_ALLOC_ATOMIC */
    const int32_t N = 10000000;
    geng_heap_init();
#ifndef GENG_ALLOC_BUMP
    GC_start_performance_measurement();
#endif
    volatile int64_t sink = 0;
    double t0 = now();
    if (!strcmp(w, "list")) {
        for (int r = 0; r < 10; r++) sink += sum_list(build_list(N));
    } else if (!strcmp(w, "tree")) {
        for (int r = 0; r < 5; r++) sink += sum_tree(build_tree(22, 1));
    } else if (!strcmp(w, "closures")) {
        for (int r = 0; r < 10; r++)
            for (int32_t i = 0; i < N; i++) {
                geng_closure *c = geng_mk_lam0(i, atomic);
                sink += ((int32_t (*)(geng_closure *, int32_t)) c->code)(c, i);
            }
    } else if (!strcmp(w, "records")) {
        for (int r = 0; r < 10; r++) {
            struct geng_rlist nil = { 0, {{0, 0}} };
            struct geng_rlist *acc = &nil;
            for (int32_t i = N; i > 0; i--) acc = geng_new_rcons(geng_new_r0(i, -i, atomic), acc);
            int64_t s = 0;
            for (struct geng_rlist *l = acc; l->tag == 1; l = l->payload.c1.f1)
                s += l->payload.c1.f0->f_x + 2 * l->payload.c1.f0->f_y;
            sink += s;
        }
    } else if (!strcmp(w, "retain")) {
        struct geng_list *keep = build_list(N);
        for (int r = 0; r < 9; r++) sink += sum_list(build_list(N));
        sink += sum_list(keep);
    } else {
        geng_crash("unknown workload");
    }
    double dt = now() - t0;
    unsigned long long n = geng_alloc_counter();
    printf("workload=%s sink=%lld seconds=%.3f allocs=%llu alloc_MiB=%.0f ns_per_alloc=%.2f", w,
           (long long) sink, dt, n, geng_alloc_byte_counter() / 1048576.0, dt * 1e9 / (double) n);
#ifndef GENG_ALLOC_BUMP
    printf(" markers=%d gc_no=%lu heap_MiB=%.1f gc_total_ms=%lu", GC_get_parallel() + 1, (unsigned long) GC_get_gc_no(),
           GC_get_heap_size() / 1048576.0, GC_get_full_gc_total_time());
#endif
    printf("\n");
    return 0;
}
