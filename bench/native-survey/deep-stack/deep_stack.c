/* D19 with Boehm: run the Geng program on a large stack with a guard, and turn
 * a guard-page fault into a Geng-shaped "stack exhausted" crash with its own
 * exit code, while Boehm scans that stack conservatively.
 *
 *   deep_stack <mode> <workload> <n>
 *
 * mode:
 *   thread   main() does GC_INIT, then runs the program on a GC_pthread_create'd
 *            thread with a GENG_STACK_MiB stack (default 1024) and a
 *            GENG_GUARD_KiB guard (default 1024); the thread installs a
 *            sigaltstack and a SIGSEGV/SIGBUS handler.
 *   rlimit   main() raises RLIMIT_STACK to GENG_STACK_MiB and re-execs itself
 *            once (the kernel sizes the main stack's growth limit at exec), then
 *            runs the program on the main thread. The guard is the kernel's
 *            stack_guard_gap (256 pages).
 *   plain    no stack setup at all: whatever ulimit -s says, no handler.
 *
 * workload:
 *   count  n      non-tail `count n = if n == 0 then 0 else 1 + count (n-1)`,
 *                 no heap. Reports the frame size.
 *   sum    n      build an n-cell List Int (Boehm heap, a tail-recursive
 *                 loop), then the naive non-tail `sum (x :: xs) = x + sum xs`.
 *   gcdeep n      `hold n`: each frame allocates a cell, stores a check value
 *                 in it and keeps the pointer only in its own frame, recurses,
 *                 and checks the cell on the way back. At the bottom it
 *                 allocates 2 GiB of garbage in 64-byte objects and times one
 *                 GC_gcollect(). A cell the conservative stack scan missed
 *                 would be reused and fail its check (exit 4).
 *                 GENG_HIDE_POINTERS=1 disguises each frame's pointer: the
 *                 negative control, which must fail the check.
 *                 GENG_NO_CELLS=1 allocates nothing per frame, so the timed
 *                 collection's pause is the deep stack's scan alone.
 *   gcflat n      the same n live cells held from one heap array instead of
 *                 n frames, same garbage, same timed GC_gcollect(): the
 *                 control that separates stack-scan cost from marking.
 */
#define _GNU_SOURCE
#define GC_THREADS
#include <gc.h>

#include <errno.h>
#include <pthread.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <time.h>
#include <unistd.h>

#define GENG_EXIT_STACK_EXHAUSTED 3

static double now(void) {
    struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

/* ---- the program ------------------------------------------------------ */

struct geng_list {
    int32_t tag;
    union { struct { int32_t f0; struct geng_list *f1; } c1; } payload;
};
static struct geng_list geng_nil = { 0, {{0, 0}} };

__attribute__((noinline)) static struct geng_list *geng_new_cons(int32_t h, struct geng_list *t) {
    struct geng_list *it = GC_MALLOC(sizeof *it);
    if (!it) { fprintf(stderr, "geng: out of memory\n"); exit(2); }
    it->tag = 1; it->payload.c1.f0 = h; it->payload.c1.f1 = t;
    return it;
}

static int32_t geng_prim_i32_add(int32_t a, int32_t b) { return (int32_t) ((uint32_t) a + (uint32_t) b); }

static char *volatile deepest_sp; /* lowest stack address seen, for frame size */

/* Low's shape: a switch on the tag, the recursive call's result in a temp. */
__attribute__((noinline)) static int32_t count(int32_t n) {
    char here;
    if ((char *) &here < deepest_sp) deepest_sp = &here;
    int32_t t;
    switch (n == 0) {
    case 1: t = 0; break;
    default: { int32_t r = count(n - 1); t = geng_prim_i32_add(1, r); break; }
    }
    return t;
}

__attribute__((noinline)) static int32_t sum(struct geng_list *l) {
    int32_t t;
    switch (l->tag) {
    case 0: t = 0; break;
    case 1: { int32_t r = sum(l->payload.c1.f1); t = geng_prim_i32_add(l->payload.c1.f0, r); break; }
    default: abort();
    }
    return t;
}

static int hide_pointers, no_cells;
static double gc_pause_ms;
static unsigned long gc_before, gc_after;

__attribute__((noinline)) static int32_t hold(int32_t n) {
    char here;
    if ((char *) &here < deepest_sp) deepest_sp = &here;
    if (n == 0) {
        gc_before = GC_get_gc_no();
        for (long i = 0; i < (2L << 30) / 64; i++) {
            void **p = GC_MALLOC(64);
            p[0] = (void *) i;
        }
        double t0 = now();
        GC_gcollect();
        gc_pause_ms = (now() - t0) * 1e3;
        gc_after = GC_get_gc_no();
        return 0;
    }
    if (no_cells) {
        /* Frames only: the pause is then the scan of the stack itself. */
        return geng_prim_i32_add(hold(n - 1), 1);
    }
    struct geng_list *mine = geng_new_cons(n ^ 0x5a5a5a5a, &geng_nil);
    int32_t r;
    if (hide_pointers) {
        /* Negative control: the frame keeps only a disguised pointer, which a
         * conservative scan cannot recognise, so the cell must be reclaimed
         * and the check below must fail. Shows the check has teeth. */
        volatile uintptr_t disguised = (uintptr_t) mine ^ (uintptr_t) 0xa5a5a5a5a5a5a5a5u;
        mine = NULL;
        r = hold(n - 1);
        mine = (struct geng_list *) (disguised ^ (uintptr_t) 0xa5a5a5a5a5a5a5a5u);
    } else {
        r = hold(n - 1);
    }
    /* The pointer lives only in this frame across the call. */
    if (mine->tag != 1 || mine->payload.c1.f0 != (n ^ 0x5a5a5a5a) || mine->payload.c1.f1 != &geng_nil) {
        fprintf(stderr, "geng: cell at depth %d was collected while live\n", n);
        exit(4);
    }
    return geng_prim_i32_add(r, 1);
}

/* The control for gcdeep: the same n live cells, reachable from one heap
 * array instead of n stack frames, so the pause difference is the stack scan. */
static int32_t hold_flat(int32_t n) {
    struct geng_list **cells = GC_MALLOC(sizeof *cells * (size_t) (n ? n : 1));
    for (int32_t i = 0; i < n; i++) cells[i] = geng_new_cons(i ^ 0x5a5a5a5a, &geng_nil);
    int32_t r = hold(0);
    for (int32_t i = 0; i < n; i++)
        if (cells[i]->payload.c1.f0 != (i ^ 0x5a5a5a5a)) { fprintf(stderr, "geng: flat cell %d lost\n", i); exit(4); }
    return r + n;
}

static const char *workload;
static long arg_n;

static void *geng_program(void *unused) {
    (void) unused;
    char base;
    deepest_sp = &base;
    double t0 = now();
    if (!strcmp(workload, "count")) {
        int32_t r = count((int32_t) arg_n);
        printf("count %ld = %d  frame_bytes=%.1f  depth_per_GiB=%.0f", arg_n, r,
               (double) (&base - deepest_sp) / (double) arg_n,
               (double) (1L << 30) / ((double) (&base - deepest_sp) / (double) arg_n));
    } else if (!strcmp(workload, "sum")) {
        struct geng_list *l = &geng_nil;
        for (long i = arg_n; i > 0; i--) l = geng_new_cons((int32_t) i, l);
        double t1 = now();
        int32_t r = sum(l);
        printf("sum %ld = %d  build_s=%.3f sum_s=%.3f gc_no=%lu heap_MiB=%.0f", arg_n, r,
               t1 - t0, now() - t1, (unsigned long) GC_get_gc_no(), GC_get_heap_size() / 1048576.0);
    } else if (!strcmp(workload, "gcdeep")) {
        int32_t r = hold((int32_t) arg_n);
        printf("gcdeep %ld = %d  stack_used_MiB=%.1f collections_during=%lu gc_pause_ms=%.1f heap_MiB=%.0f",
               arg_n, r, (double) (&base - deepest_sp) / 1048576.0, gc_after - gc_before,
               gc_pause_ms, GC_get_heap_size() / 1048576.0);
    } else if (!strcmp(workload, "gcflat")) {
        int32_t r = hold_flat((int32_t) arg_n);
        printf("gcflat %ld = %d  collections_during=%lu gc_pause_ms=%.1f heap_MiB=%.0f",
               arg_n, r, gc_after - gc_before, gc_pause_ms, GC_get_heap_size() / 1048576.0);
    }
    printf("  total_s=%.3f\n", now() - t0);
    fflush(stdout);
    return NULL;
}

/* ---- D19: the guard and the handler ---------------------------------- */

static char *stack_lo, *stack_hi;
static size_t guard_bytes;

static void write_str(const char *s) { ssize_t r = write(2, s, strlen(s)); (void) r; }

static void on_fault(int sig, siginfo_t *info, void *ctx) {
    (void) ctx;
    char *addr = info->si_addr;
    /* Inside the guard, or just under the stack's low end: stack exhaustion. */
    if (stack_lo && addr >= stack_lo - guard_bytes - 65536 && addr < stack_lo + 65536) {
        write_str("\n-- STACK EXHAUSTED ----------------------------------------------------------\n\n"
                  "The program recursed deeper than its stack allows. This is usually a\n"
                  "recursive function over a very long list or a very deep structure that\n"
                  "is not tail recursive.\n\n");
        _exit(GENG_EXIT_STACK_EXHAUSTED);
    }
    /* Anything else is a real fault: restore the default and let it happen. */
    signal(sig, SIG_DFL);
    raise(sig);
}

static void install_handler(void) {
    static __thread char *alt;
    alt = malloc(SIGSTKSZ * 4);
    stack_t ss = { .ss_sp = alt, .ss_size = SIGSTKSZ * 4, .ss_flags = 0 };
    if (sigaltstack(&ss, NULL) != 0) { perror("sigaltstack"); exit(2); }
    struct sigaction sa;
    memset(&sa, 0, sizeof sa);
    sa.sa_sigaction = on_fault;
    sa.sa_flags = SA_SIGINFO | SA_ONSTACK;
    sigemptyset(&sa.sa_mask);
    sigaction(SIGSEGV, &sa, NULL);
    sigaction(SIGBUS, &sa, NULL);
}

static void *thread_main(void *arg) {
    pthread_attr_t a;
    pthread_getattr_np(pthread_self(), &a);
    void *lo; size_t sz;
    pthread_attr_getstack(&a, &lo, &sz);
    pthread_attr_getguardsize(&a, &guard_bytes);
    stack_lo = lo; stack_hi = (char *) lo + sz;
    pthread_attr_destroy(&a);
    install_handler();
    return geng_program(arg);
}

static size_t env_size(const char *name, size_t dflt) {
    const char *e = getenv(name);
    return e ? strtoull(e, NULL, 10) : dflt;
}

int main(int argc, char **argv) {
    if (argc < 4) { fprintf(stderr, "usage: %s thread|rlimit|plain count|sum|gcdeep|gcflat N\n", argv[0]); return 2; }
    const char *mode = argv[1];
    workload = argv[2];
    arg_n = strtol(argv[3], NULL, 10);
    hide_pointers = getenv("GENG_HIDE_POINTERS") != NULL;
    no_cells = getenv("GENG_NO_CELLS") != NULL;
    size_t stack = env_size("GENG_STACK_MiB", 1024) << 20;

    if (!strcmp(mode, "rlimit") && !getenv("GENG_REEXECED")) {
        struct rlimit rl;
        getrlimit(RLIMIT_STACK, &rl);
        if (rl.rlim_cur != RLIM_INFINITY && rl.rlim_cur < stack) {
            rl.rlim_cur = stack;
            if (rl.rlim_max != RLIM_INFINITY && rl.rlim_max < stack) rl.rlim_cur = rl.rlim_max;
            if (setrlimit(RLIMIT_STACK, &rl) != 0) { perror("setrlimit"); return 2; }
        }
        setenv("GENG_REEXECED", "1", 1);
        execv("/proc/self/exe", argv);
        perror("execv");
        return 2;
    }

    GC_INIT();

    if (!strcmp(mode, "thread")) {
        pthread_attr_t a;
        pthread_attr_init(&a);
        pthread_attr_setstacksize(&a, stack);
        pthread_attr_setguardsize(&a, env_size("GENG_GUARD_KiB", 1024) << 10);
        pthread_t t;
        int rc = pthread_create(&t, &a, thread_main, NULL); /* GC_pthread_create via gc.h */
        if (rc) { fprintf(stderr, "pthread_create: %s\n", strerror(rc)); return 2; }
        pthread_join(t, NULL);
    } else if (!strcmp(mode, "rlimit")) {
        struct rlimit rl;
        getrlimit(RLIMIT_STACK, &rl);
        /* The main stack's low end is (top - rlimit); the top is where
         * /proc/self/maps says [stack] ends. */
        FILE *m = fopen("/proc/self/maps", "r");
        char line[512];
        while (fgets(line, sizeof line, m)) {
            if (strstr(line, "[stack]")) {
                unsigned long lo, hi;
                sscanf(line, "%lx-%lx", &lo, &hi);
                stack_hi = (char *) hi;
                stack_lo = (char *) hi - rl.rlim_cur;
            }
        }
        fclose(m);
        guard_bytes = 256 * 4096;
        install_handler();
        geng_program(NULL);
    } else {
        geng_program(NULL);
    }
    return 0;
}

