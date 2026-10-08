/* A C host for docs/m3-embed.md's prototypes.
 *
 *     host check          every export, every status, the heap afterwards
 *     host crashes N      N stacks exhausted while allocating, then the heap
 *     host threads T N    T threads making N calls each, at once
 *     host time           the cost of a call, and of the work behind it
 *     host unusable       a crash inside the runtime, then every call
 *                         GENG_UNUSABLE (D618; the `runtime` mode's only)
 *
 * It prints one line per check and exits 1 on the first that fails. */

#include <pthread.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#include "probe.h"

static int failures;

#define CHECK(cond, ...)                                     \
    do {                                                     \
        if (!(cond)) {                                       \
            printf("FAIL %s:%d: ", __FILE__, __LINE__);      \
            printf(__VA_ARGS__);                             \
            printf("\n");                                    \
            failures++;                                      \
        }                                                    \
    } while (0)

static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}

static const char *error(void) {
    const char *m;
    size_t n;
    probe_last_error(&m, &n);
    static char copy[1100];
    snprintf(copy, sizeof copy, "%.*s", (int) n, m);
    return copy;
}

static geng_status triple(void *ctx, int32_t arg, int32_t *out) {
    (*(int *) ctx)++;
    *out = arg * 3;
    return GENG_OK;
}

static geng_status failing(void *ctx, int32_t arg, int32_t *out) {
    (void) ctx, (void) arg, (void) out;
    return GENG_CRASH;
}

static geng_status reentering(void *ctx, int32_t arg, int32_t *out) {
    *(geng_status *) ctx = probe_add1(arg, out);
    *out = arg;
    return GENG_OK;
}

/* A handle kept across the whole run, read again after each phase. */
static geng_handle kept;

static void heap_ok(const char *after) {
    int32_t v = 0;
    geng_status s = probe_lookup(kept, 777, &v);
    CHECK(s == GENG_OK && v == 1554, "after %s: lookup on the kept handle: status %d, %d", after, s, v);
    s = probe_fromTable(500, &v);
    CHECK(s == GENG_OK && v == 1000, "after %s: fromTable: status %d, %d", after, s, v);
    s = probe_churn(20000, &v);
    CHECK(s == GENG_OK && v == 4096, "after %s: churn: status %d, %d", after, s, v);
}

static void check(void) {
    int32_t v = 0;
    geng_status s;
    CHECK(probe_add1(1, &v) == GENG_NOT_INITIALIZED, "a call before init");
    CHECK(probe_init() == GENG_OK, "init");
    CHECK(probe_init() == GENG_OK, "init again");

    CHECK(probe_add1(41, &v) == GENG_OK && v == 42, "add1: %d", v);
    CHECK(probe_fib(25, &v) == GENG_OK && v == 75025, "fib: %d", v);
    CHECK(probe_build(100000, &kept) == GENG_OK, "build");
    CHECK(probe_collect() == GENG_OK, "collect");
    heap_ok("a collection");

    /* Strings both ways, and one that is not UTF-8. */
    geng_handle name, greeting;
    const char *ascii = "Gilbert";
    CHECK(probe_string_from_utf8((const uint8_t *) ascii, strlen(ascii), &name) == GENG_OK, "string_from_utf8");
    CHECK(probe_greet(name, &greeting) == GENG_OK, "greet");
    const uint8_t *bytes;
    size_t length;
    CHECK(probe_string_to_utf8(greeting, &bytes, &length) == GENG_OK, "string_to_utf8");
    CHECK(length == strlen("hello, Gilbert (7)") && memcmp(bytes, "hello, Gilbert (7)", length) == 0, "greet's answer: %.*s",
          (int) length, (const char *) bytes);
    const char *korean = "\xea\xb8\xb8\xeb\xb2\x84\xed\x8a\xb8";
    geng_handle k, kg;
    CHECK(probe_string_from_utf8((const uint8_t *) korean, strlen(korean), &k) == GENG_OK, "string_from_utf8, Hangul");
    CHECK(probe_greet(k, &kg) == GENG_OK && probe_string_to_utf8(kg, &bytes, &length) == GENG_OK, "greet, Hangul");
    CHECK(length > 4 && memcmp(bytes + length - 4, " (3)", 4) == 0, "greet counts characters: %.*s", (int) length, (const char *) bytes);
    geng_handle bad;
    CHECK(probe_string_from_utf8((const uint8_t *) "\xc3\x28", 2, &bad) == GENG_BAD_UTF8, "a String that is not UTF-8");

    /* Handles: released, of the wrong type, never made. */
    CHECK(probe_lookup(greeting, 1, &v) == GENG_TYPE_ERROR, "a String where a Dict is asked for");
    CHECK(probe_release(greeting) == GENG_OK, "release");
    CHECK(probe_release(greeting) == GENG_INVALID_HANDLE, "release twice");
    CHECK(probe_string_to_utf8(greeting, &bytes, &length) == GENG_INVALID_HANDLE, "a released handle");
    CHECK(probe_lookup(0x12345678, 1, &v) == GENG_INVALID_HANDLE, "a handle never made");

    /* Crashes, each followed by an ordinary call. */
    s = probe_check(-1, &v);
    CHECK(s == GENG_CRASH, "Debug.todo: status %d", s);
    CHECK(strstr(error(), "check: a negative number") != NULL, "Debug.todo's message: %s", error());
    CHECK(probe_check(5, &v) == GENG_OK && v == 5, "a call after Debug.todo");
    s = probe_deep(100000000, &v);
    CHECK(s == GENG_CRASH, "the stack exhausted: status %d", s);
    CHECK(strstr(error(), "stack exhausted") != NULL, "its message: %s", error());
    CHECK(probe_deep(100000, &v) == GENG_OK, "a deep call after the stack was exhausted");
    s = probe_deepAlloc(100000000, &v);
    CHECK(s == GENG_CRASH, "the stack exhausted while allocating: status %d (%s)", s, error());
    heap_ok("the stack exhausted while allocating");

    /* A host function as a Geng closure; one that fails; one that calls in. */
    int calls = 0;
    geng_handle f;
    CHECK(probe_fn_of_i32_i32(triple, &calls, &f) == GENG_OK, "fn_of_i32_i32");
    CHECK(probe_applyTwice(f, 2, &v) == GENG_OK && v == 18 && calls == 2, "applyTwice: %d, %d calls", v, calls);
    geng_handle g;
    probe_fn_of_i32_i32(failing, NULL, &g);
    CHECK(probe_applyTwice(g, 2, &v) == GENG_CRASH, "a host function that fails");
    geng_status inner = GENG_OK;
    geng_handle h;
    probe_fn_of_i32_i32(reentering, &inner, &h);
    CHECK(probe_applyTwice(h, 2, &v) == GENG_OK && inner == GENG_REENTRANT, "a call from a callback: %d", inner);
    heap_ok("the callbacks");

    CHECK(probe_collect() == GENG_OK, "collect");
    heap_ok("a last collection");
    uint64_t minors, majors, live;
    probe_stats(&minors, &majors, &live);
    printf("check: %s, %d failed; %llu minor and %llu whole collections, %llu handles live\n", failures ? "FAIL" : "ok", failures,
           (unsigned long long) minors, (unsigned long long) majors, (unsigned long long) live);
}

/* Weak, since only the runtime's library has it. */
#pragma weak probe_crash_in_runtime

static void unusable(void) {
    CHECK(probe_crash_in_runtime != NULL, "this library has no probe_crash_in_runtime: build it in the `runtime` mode");
    if (failures) return;
    probe_init();
    int32_t v;
    CHECK(probe_add1(1, &v) == GENG_OK && v == 2, "add1 before");
    geng_status s = probe_crash_in_runtime();
    CHECK(s == GENG_UNUSABLE, "the crash: status %d", s);
    const char *why = error();
    CHECK(strstr(why, "unusable") != NULL && strstr(why, "a crash the harness made") != NULL, "last_error: %s", why);
    CHECK(probe_add1(1, &v) == GENG_UNUSABLE, "add1 after");
    CHECK(probe_release(1) == GENG_UNUSABLE, "release after");
    CHECK(probe_init() == GENG_UNUSABLE, "init after");
    CHECK(strcmp(error(), why) == 0, "last_error kept: %s", error());
    printf("unusable: %s, %d failed; %s\n", failures ? "FAIL" : "ok", failures, why);
}

static void crashes(int n) {
    probe_init();
    probe_build(100000, &kept);
    int32_t v;
    unsigned seed = 1;
    for (int i = 0; i < n; i++) {
        seed = seed * 1103515245 + 12345;
        geng_status s = probe_deepAlloc(100000000 + (int) (seed % 1000000), &v);
        CHECK(s == GENG_CRASH, "round %d: status %d (%s)", i, s, error());
        if (s == GENG_NOT_INITIALIZED || s == GENG_UNUSABLE) {
            printf("crashes: poisoned at round %d: %s\n", i, error());
            break;
        }
        heap_ok("a stack exhausted while allocating");
        if (failures) {
            printf("crashes: the heap failed after round %d: %s\n", i, error());
            break;
        }
    }
    printf("crashes: %s, %d rounds, %d failed\n", failures ? "FAIL" : "ok", n, failures);
}

typedef struct {
    int n, id, bad;
} worker;

static void *work(void *arg) {
    worker *w = arg;
    for (int i = 0; i < w->n; i++) {
        int32_t v;
        if (probe_add1(i, &v) != GENG_OK || v != i + 1) w->bad++;
        if (i % 100 == 0 && (probe_lookup(kept, w->id + 1, &v) != GENG_OK || v != 2 * (w->id + 1))) w->bad++;
        if (i % 1000 == 0 && (probe_churn(5000, &v) != GENG_OK || v != 4096)) w->bad++;
    }
    return NULL;
}

static void threads(int t, int n) {
    probe_init();
    probe_build(100000, &kept);
    pthread_t ids[64];
    worker ws[64];
    double start = now();
    for (int i = 0; i < t; i++) {
        ws[i] = (worker) {n, i, 0};
        pthread_create(&ids[i], NULL, work, &ws[i]);
    }
    int bad = 0;
    for (int i = 0; i < t; i++) {
        pthread_join(ids[i], NULL);
        bad += ws[i].bad;
    }
    double took = now() - start;
    heap_ok("the threads");
    printf("threads: %s, %d threads x %d calls, %d bad, %.3f s, %.0f ns a call\n", bad || failures ? "FAIL" : "ok", t, n, bad, took,
           took * 1e9 / ((double) t * n));
    failures += bad;
}

static void timing(void) {
    probe_init();
    int32_t v;
    for (int i = 0; i < 100000; i++) probe_add1(i, &v);
    int n = 2000000;
    double start = now();
    for (int i = 0; i < n; i++) probe_add1(i, &v);
    double t = now() - start;
    printf("time: add1 %.0f ns a call\n", t * 1e9 / n);
    start = now();
    probe_fib(32, &v);
    printf("time: fib 32 %.3f s\n", now() - start);
    start = now();
    probe_churn(4000000, &v);
    printf("time: churn 4000000 %.3f s\n", now() - start);
    int calls = 0;
    geng_handle f;
    probe_fn_of_i32_i32(triple, &calls, &f);
    n = 200000;
    start = now();
    for (int i = 0; i < n; i++) probe_applyTwice(f, 1, &v);
    t = now() - start;
    printf("time: applyTwice with a host function %.0f ns a call\n", t * 1e9 / n);
}

#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>

static long rss_kb(void) {
    FILE *f = fopen("/proc/self/statm", "r");
    long pages = 0, resident = 0;
    if (f) {
        if (fscanf(f, "%ld %ld", &pages, &resident) != 2) resident = 0;
        fclose(f);
    }
    return resident * (sysconf(_SC_PAGESIZE) / 1024);
}

static long vm_kb(void) {
    FILE *f = fopen("/proc/self/statm", "r");
    long pages = 0;
    if (f) {
        if (fscanf(f, "%ld", &pages) != 1) pages = 0;
        fclose(f);
    }
    return pages * (sysconf(_SC_PAGESIZE) / 1024);
}

/* What init costs: its time, and the process's memory before and after. */
static void startup(void) {
    long rss = rss_kb(), vm = vm_kb();
    double start = now();
    probe_init();
    double took = now() - start;
    int32_t v;
    start = now();
    probe_add1(1, &v);
    double first = now() - start;
    printf("startup: init %.3f ms, first call %.3f ms; resident %ld -> %ld KB, mapped %ld -> %ld MB\n", took * 1e3, first * 1e3, rss,
           rss_kb(), vm / 1024, vm_kb() / 1024);
}

/* A host that forks after init, as Python's multiprocessing did by default:
 * the child calls in, with five seconds to answer. */
static void forked(void) {
    probe_init();
    int32_t v;
    probe_build(1000, &kept);
    pid_t child = fork();
    if (child == 0) {
        alarm(5);
        geng_status s = probe_add1(1, &v);
        s = s == GENG_OK ? probe_churn(100000, &v) : s;
        _exit(s == GENG_OK && v == 4096 ? 0 : 3);
    }
    int status;
    waitpid(child, &status, 0);
    if (WIFSIGNALED(status)) printf("fork: the child was killed by signal %d (%s)\n", WTERMSIG(status), WTERMSIG(status) == SIGALRM ? "it never answered" : "a crash");
    else printf("fork: the child exited %d%s\n", WEXITSTATUS(status), WEXITSTATUS(status) == 0 ? ", its calls answered" : "");
    CHECK(probe_lookup(kept, 7, &v) == GENG_OK && v == 14, "the parent after the fork");
}

int main(int argc, char **argv) {
    if (argc < 2) return 2;
    if (strcmp(argv[1], "check") == 0) check();
    else if (strcmp(argv[1], "crashes") == 0) crashes(atoi(argv[2]));
    else if (strcmp(argv[1], "threads") == 0) threads(atoi(argv[2]), atoi(argv[3]));
    else if (strcmp(argv[1], "time") == 0) timing();
    else if (strcmp(argv[1], "startup") == 0) startup();
    else if (strcmp(argv[1], "fork") == 0) forked();
    else if (strcmp(argv[1], "unusable") == 0) unusable();
    else return 2;
    return failures ? 1 : 0;
}
