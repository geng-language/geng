/* A C host for the generated library (bench/embed/generated, docs/m3-embed.md
 * §EM17, §EM18): every export, every status, and every maker, reader and
 * caller the header has. */
#define _GNU_SOURCE

#include "gen.h"

#include <pthread.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

static int failed = 0;

#define CHECK(cond, what)                                    \
    do {                                                     \
        if (!(cond)) {                                       \
            printf("FAIL %s (line %d)\n", what, __LINE__);   \
            failed++;                                        \
        }                                                    \
    } while (0)

static geng_status times3(void *ctx, int32_t n, int32_t *out) {
    *(int *) ctx += 1;
    *out = n * 3;
    return GENG_OK;
}

static geng_status refuses(void *ctx, int32_t n, int32_t *out) {
    (void) ctx, (void) n, (void) out;
    return GENG_CRASH;
}

static geng_status reenters(void *ctx, int32_t n, int32_t *out) {
    (void) ctx;
    geng_status s = gen_add1(n, out);
    return s == GENG_REENTRANT ? (*out = -7, GENG_OK) : GENG_CRASH;
}

static geng_status odd(void *ctx, int32_t n, bool *out) {
    (void) ctx;
    *out = n % 2 != 0;
    return GENG_OK;
}

/* Handed a String it may not read (a call from here would be GENG_REENTRANT),
 * it answers the handle it was handed, which stays its own to release. */
static geng_status same(void *ctx, geng_handle s, geng_handle *out) {
    geng_handle *seen = ctx;
    seen[seen[0] + 1] = s;
    seen[0]++;
    *out = s;
    return GENG_OK;
}

/* D633: handed a String, it reads it, and releases it, from inside the call;
 * a maker from here is still GENG_REENTRANT. */
static geng_status count_bytes(void *ctx, geng_handle s, int32_t *out) {
    geng_handle point;
    const uint8_t *bytes;
    size_t length;
    if (gen_string_to_utf8(s, &bytes, &length) != GENG_OK) return GENG_CRASH;
    if (gen_Point_new(1, 2.0, &point) != GENG_REENTRANT) return GENG_CRASH;
    if (gen_release(s) != GENG_OK) return GENG_CRASH;
    *(int *) ctx += 1;
    *out = (int32_t) length;
    return GENG_OK;
}

/* malloc, the process's, failing when asked: glibc's own is
 * __libc_malloc, and the library's malloc is this one, since the executable's
 * symbol comes first. */
extern void *__libc_malloc(size_t);
static int starve;

void *malloc(size_t n) { return starve ? NULL : __libc_malloc(n); }

/* N5: a young String's bytes, lent from inside a host function, need
 * malloc's memory. Without it the read is GENG_CRASH and says why, and the
 * host's process goes on; with it the same read answers. */
static geng_status starved(void *ctx, geng_handle s, int32_t *out) {
    const uint8_t *bytes;
    size_t length;
    const char *m;
    size_t n;
    starve = 1;
    geng_status refused = gen_string_to_utf8(s, &bytes, &length);
    starve = 0;
    gen_last_error(&m, &n);
    if (refused != GENG_CRASH || memmem(m, n, "out of memory", 13) == NULL) return GENG_CRASH;
    if (gen_string_to_utf8(s, &bytes, &length) != GENG_OK) return GENG_CRASH;
    if (gen_release(s) != GENG_OK) return GENG_CRASH;
    *(int *) ctx += 1;
    *out = (int32_t) length;
    return GENG_OK;
}

/* A host function a Geng record carries, read and called from inside one:
 * reading the record is a read, and calling what it holds is not. */
static geng_status reads_inside(void *ctx, int32_t n, int32_t *out) {
    geng_handle item = *(geng_handle *) ctx, label;
    int32_t tag, count;
    if (gen_Item_tag(item, &tag) != GENG_OK || tag != gen_Item_Named) return GENG_CRASH;
    if (gen_Item_Named_count(item, &count) != GENG_OK) return GENG_CRASH;
    if (gen_Item_Named_label(item, &label) != GENG_OK || gen_release(label) != GENG_OK) return GENG_CRASH;
    if (gen_Item_Plain_0(item, &tag) != GENG_TYPE_ERROR) return GENG_CRASH;
    *out = n + count;
    return GENG_OK;
}

/* D636: a host function that says it has been entered, and then waits to be
 * let go, so that another thread forks while its call is suspended. */
static int entered[2], let_go[2];

static geng_status waits(void *ctx, int32_t n, int32_t *out) {
    (void) ctx;
    char c = 0;
    if (write(entered[1], &c, 1) != 1 || read(let_go[0], &c, 1) != 1) return GENG_CRASH;
    *out = n + 1;
    return GENG_OK;
}

static void *calls_waits(void *arg) {
    static int32_t answer;
    geng_handle f;
    if (gen_fn1_Int_Int_new(waits, NULL, &f) != GENG_OK) return (void *) 1;
    /* applyTwice: the first application waits, the second is let go too. */
    geng_status s = gen_applyTwice(f, 1, &answer);
    *(geng_status *) arg = s;
    return answer == 3 ? NULL : (void *) 1;
}

/* D636: a host function that forks from inside the call, the first time. The
 * child goes on with the call; the parent waits for it here. */
static pid_t parent;

static geng_status forks(void *ctx, int32_t n, int32_t *out) {
    int *count = ctx;
    if ((*count)++ == 0) {
        pid_t child = fork();
        if (child < 0) return GENG_CRASH;
        if (child > 0) {
            int how;
            if (waitpid(child, &how, 0) != child || !WIFEXITED(how) || WEXITSTATUS(how) != 0) return GENG_CRASH;
        }
    }
    *out = n * 2;
    return GENG_OK;
}

static int is_string(geng_handle s, const char *want) {
    const uint8_t *bytes;
    size_t length;
    return gen_string_to_utf8(s, &bytes, &length) == GENG_OK && length == strlen(want) && memcmp(bytes, want, length) == 0;
}

static geng_handle string(const char *text) {
    geng_handle s = 0;
    if (gen_string_from_utf8((const uint8_t *) text, strlen(text), &s) != GENG_OK) printf("FAIL string_from_utf8\n");
    return s;
}

static void show_error(void) {
    const char *m;
    size_t n;
    gen_last_error(&m, &n);
    printf("  last_error: %.*s\n", (int) n, m);
}

int main(void) {
    int32_t i;
    CHECK(gen_add1(1, &i) == GENG_NOT_INITIALIZED, "a call before init");
    CHECK(gen_init() == GENG_OK, "init");
    CHECK(gen_add1(41, &i) == GENG_OK && i == 42, "add1");
    CHECK(gen_fib(20, &i) == GENG_OK && i == 6765, "fib");
    CHECK(gen_plus(2, 3, &i) == GENG_OK && i == 5, "plus, point-free");

    geng_handle name, greeting;
    CHECK(gen_string_from_utf8((const uint8_t *) "C", 1, &name) == GENG_OK, "string_from_utf8");
    CHECK(gen_greet(name, &greeting) == GENG_OK, "greet");
    const uint8_t *bytes;
    size_t length;
    CHECK(gen_string_to_utf8(greeting, &bytes, &length) == GENG_OK && length == 9 && memcmp(bytes, "Hello, C!", 9) == 0, "greet's answer");

    /* Bytes, which need not be UTF-8: a NUL, a lone continuation, 0xFF. */
    static const uint8_t raw[] = {0x00, 0x80, 0xFF, 'a', 0xC3};
    geng_handle blob, none, wrong;
    CHECK(gen_bytes_from(raw, sizeof raw, &blob) == GENG_OK, "bytes_from");
    CHECK(gen_byteSum(blob, &i) == GENG_OK && i == 5000 + 0x80 + 0xFF + 'a' + 0xC3, "byteSum");
    CHECK(gen_bytes_from(raw, 0, &none) == GENG_OK && gen_byteSum(none, &i) == GENG_OK && i == 0, "bytes_from, empty");
    /* N6: (NULL, 0) is empty, and is not memcpy's NULL. */
    geng_handle nothing = 0, empty = 0;
    CHECK(gen_bytes_from(NULL, 0, &nothing) == GENG_OK && gen_byteSum(nothing, &i) == GENG_OK && i == 0 && gen_release(nothing) == GENG_OK, "bytes_from(NULL, 0)");
    CHECK(gen_string_from_utf8(NULL, 0, &empty) == GENG_OK && is_string(empty, ""), "string_from_utf8(NULL, 0)");
    CHECK(gen_byteSum(name, &i) == GENG_TYPE_ERROR, "a String where Bytes are asked for");
    CHECK(gen_greet(blob, &wrong) == GENG_TYPE_ERROR, "Bytes where a String is asked for");
    CHECK(gen_release(blob) == GENG_OK && gen_release(none) == GENG_OK, "release Bytes");

    int calls = 0;
    geng_handle f;
    CHECK(gen_fn1_Int_Int_new(times3, &calls, &f) == GENG_OK, "fn1_Int_Int_new");
    CHECK(gen_applyTwice(f, 5, &i) == GENG_OK && i == 45 && calls == 2, "applyTwice");

    geng_handle bad;
    CHECK(gen_fn1_Int_Int_new(refuses, NULL, &bad) == GENG_OK, "a host function that fails");
    CHECK(gen_applyTwice(bad, 5, &i) == GENG_CRASH, "a failing host function crashes the call");
    show_error();

    geng_handle again;
    CHECK(gen_fn1_Int_Int_new(reenters, NULL, &again) == GENG_OK, "a host function that calls in");
    CHECK(gen_applyTwice(again, 5, &i) == GENG_OK && i == -7, "a call from a host function is GENG_REENTRANT");

    geng_handle table, dict, answer;
    CHECK(gen_table(&table) == GENG_OK, "table");
    CHECK(gen_build(10, &dict) == GENG_OK, "build");
    CHECK(gen_lookup(table, 31, &answer) == GENG_OK, "lookup");
    CHECK(gen_release(answer) == GENG_OK, "release");
    CHECK(gen_release(answer) == GENG_INVALID_HANDLE, "release twice");
    CHECK(gen_lookup(name, 3, &answer) == GENG_TYPE_ERROR, "a String where a Dict is asked for");
    CHECK(gen_lookup(f, 3, &answer) == GENG_TYPE_ERROR, "a function where a Dict is asked for");
    CHECK(gen_applyTwice(table, 3, &i) == GENG_TYPE_ERROR, "a Dict where a function is asked for");

    bool even;
    CHECK(gen_isEven(4, &even) == GENG_OK && even, "isEven 4");
    CHECK(gen_isEven(5, &even) == GENG_OK && !even, "isEven 5");
    gen_Order o;
    CHECK(gen_compareInts(1, 2, &o) == GENG_OK && o == gen_Order_LT, "compare LT");
    CHECK(gen_compareInts(2, 2, &o) == GENG_OK && o == gen_Order_EQ, "compare EQ");
    CHECK(gen_compareInts(3, 2, &o) == GENG_OK && o == gen_Order_GT, "compare GT");
    double d;
    CHECK(gen_widen(4000000000u, (int64_t) 1 << 40, &d) == GENG_OK && d == 4000000000.0 + 1099511627776.0, "widen");
    float fl;
    CHECK(gen_scale(1.5f, 'x', &fl) == GENG_OK && fl == 1.5f, "scale");

    gen_Color c;
    CHECK(gen_next(gen_Color_Red, &c) == GENG_OK && c == gen_Color_Green, "next Red");
    CHECK(gen_next(gen_Color_Blue, &c) == GENG_OK && c == gen_Color_Red, "next Blue");
    CHECK(gen_next(3, &c) == GENG_TYPE_ERROR, "a tag Color has not got");

    geng_handle shape, p;
    CHECK(gen_circle(2.0, &shape) == GENG_OK && gen_area(shape, &d) == GENG_OK && d == 12.0, "circle");
    CHECK(gen_square(3.0, &shape) == GENG_OK && gen_area(shape, &d) == GENG_OK && d == 9.0, "square");
    CHECK(gen_area(table, &d) == GENG_TYPE_ERROR, "a Dict where a Shape is asked for");
    CHECK(gen_point(5, 1.5, &p) == GENG_OK && gen_pointX(p, &i) == GENG_OK && i == 5, "a record");
    CHECK(gen_origin(&p) == GENG_OK && gen_pointX(p, &i) == GENG_OK && i == 0, "a record constant");
    CHECK(gen_unitIn(&i) == GENG_OK && i == 7, "the empty record, taken");
    CHECK(gen_unitOut(3) == GENG_OK, "the empty record, answered");

    geng_handle keep;
    CHECK(gen_fn1_Int_Bool_new(odd, NULL, &keep) == GENG_OK, "fn1_Int_Bool_new");
    CHECK(gen_countIf(keep, 9, &i) == GENG_OK && i == 5, "countIf, a host function answering a Bool");

    geng_handle seen[4] = {0}, retitle, titled;
    CHECK(gen_fn1_String_String_new(same, seen, &retitle) == GENG_OK, "fn1_String_String_new");
    CHECK(gen_retitle(retitle, name, &titled) == GENG_OK && seen[0] == 2, "retitle, a host function handed a String");
    CHECK(gen_string_to_utf8(titled, &bytes, &length) == GENG_OK && length == 1 && bytes[0] == 'C', "retitle's answer");
    CHECK(gen_release(seen[1]) == GENG_OK && gen_release(seen[2]) == GENG_OK, "a handle handed to a host function is the host's");

    /* D630: a record by its alias, made and read by the host. */
    double y;
    CHECK(gen_point(3, 2.5, &p) == GENG_OK && gen_Point_x(p, &i) == GENG_OK && i == 3 && gen_Point_y(p, &y) == GENG_OK && y == 2.5, "Point's readers");
    CHECK(gen_Point_new(7, 1.5, &p) == GENG_OK && gen_pointX(p, &i) == GENG_OK && i == 7, "Point_new");
    CHECK(gen_Point_x(table, &i) == GENG_TYPE_ERROR, "a Dict where a Point is asked for");
    geng_handle pair = 0, swapped = 0, first = 0;
    CHECK(gen_Pair_String_new(string("one"), string("two"), &pair) == GENG_OK, "Pair_String_new, an alias with a parameter");
    CHECK(gen_swap(pair, &swapped) == GENG_OK && gen_Pair_String_first(swapped, &first) == GENG_OK && is_string(first, "two"), "swap");

    /* D631: a custom type whose constructors are exposed. */
    geng_handle item = 0, label = 0, made = 0;
    int32_t tag;
    CHECK(gen_item(4, &item) == GENG_OK && gen_Item_tag(item, &tag) == GENG_OK && tag == gen_Item_Named, "item 4 is Named");
    CHECK(gen_Item_Named_label(item, &label) == GENG_OK && is_string(label, "item 4"), "Named's label, a flat constructor's field by name");
    CHECK(gen_Item_Named_count(item, &i) == GENG_OK && i == 4, "Named's count");
    CHECK(gen_Item_Plain_0(item, &i) == GENG_TYPE_ERROR, "Plain's field of a Named");
    CHECK(gen_item(3, &item) == GENG_OK && gen_Item_tag(item, &tag) == GENG_OK && tag == gen_Item_Plain && gen_Item_Plain_0(item, &i) == GENG_OK && i == 3, "item 3 is Plain 3");
    CHECK(gen_item(0, &item) == GENG_OK && gen_Item_tag(item, &tag) == GENG_OK && tag == gen_Item_Empty, "item 0 is Empty");
    CHECK(gen_Item_Named_new(10, string("abc"), &made) == GENG_OK && gen_itemSize(made, &i) == GENG_OK && i == 13, "Item_Named_new");
    CHECK(gen_Item_Plain_new(5, &made) == GENG_OK && gen_itemSize(made, &i) == GENG_OK && i == 5, "Item_Plain_new");
    CHECK(gen_Item_Empty_new(&made) == GENG_OK && gen_itemSize(made, &i) == GENG_OK && i == 0, "Item_Empty_new");
    CHECK(gen_Item_Named_new(1, table, &made) == GENG_TYPE_ERROR, "a Dict where Named's label is asked for");
    CHECK(gen_Item_tag(shape, &tag) == GENG_TYPE_ERROR, "a Shape where an Item is asked for");
    geng_handle maybe = 0;
    CHECK(gen_lookup(table, 5, &maybe) == GENG_OK && gen_Maybe_Int_tag(maybe, &tag) == GENG_OK && tag == gen_Maybe_Int_Just && gen_Maybe_Int_Just_0(maybe, &i) == GENG_OK && i == 25, "Maybe: Just 25");
    CHECK(gen_lookup(table, 5000, &maybe) == GENG_OK && gen_Maybe_Int_tag(maybe, &tag) == GENG_OK && tag == gen_Maybe_Int_Nothing && gen_Maybe_Int_Just_0(maybe, &i) == GENG_TYPE_ERROR, "Maybe: Nothing");
    CHECK(gen_Maybe_Int_Just_new(9, &maybe) == GENG_OK && gen_Maybe_Int_Just_0(maybe, &i) == GENG_OK && i == 9, "Maybe_Int_Just_new");

    /* D632: a function the library answers, called by the host. */
    geng_handle ops = 0, add = 0, twice = 0, fn = 0;
    CHECK(gen_ops(5, &ops) == GENG_OK, "ops");
    CHECK(gen_rec3_add_fn1_Int_Int_name_String_twice_Maybe_fn1_Int_Int_add(ops, &add) == GENG_OK && gen_fn1_Int_Int_call(add, 10, &i) == GENG_OK && i == 15, "a record's function, called");
    CHECK(gen_rec3_add_fn1_Int_Int_name_String_twice_Maybe_fn1_Int_Int_twice(ops, &twice) == GENG_OK && gen_Maybe_fn1_Int_Int_Just_0(twice, &fn) == GENG_OK && gen_fn1_Int_Int_call(fn, 10, &i) == GENG_OK && i == 20, "a Maybe's function, called");
    CHECK(gen_ops(0, &ops) == GENG_OK && gen_rec3_add_fn1_Int_Int_name_String_twice_Maybe_fn1_Int_Int_twice(ops, &twice) == GENG_OK && gen_Maybe_fn1_Int_Int_tag(twice, &tag) == GENG_OK && tag == gen_Maybe_fn1_Int_Int_Nothing, "ops 0's twice is Nothing");
    calls = 0;
    CHECK(gen_fn1_Int_Int_call(f, 4, &i) == GENG_OK && i == 12 && calls == 1, "a host function's handle, called through the caller");
    CHECK(gen_fn1_Int_Int_call(bad, 4, &i) == GENG_CRASH, "a failing host function, called through the caller");
    CHECK(gen_fn1_Int_Int_call(keep, 4, &i) == GENG_TYPE_ERROR, "an Int -> Bool where an Int -> Int is asked for");

    /* D633: reads from inside a host function. */
    int counted = 0;
    geng_handle counter = 0, inside = 0;
    CHECK(gen_fn1_String_Int_new(count_bytes, &counted, &counter) == GENG_OK, "fn1_String_Int_new");
    CHECK(gen_measure(counter, string("four"), &i) == GENG_OK && i == 9 && counted == 2, "measure: a host function reads its String");
    int starvings = 0;
    geng_handle starving = 0;
    CHECK(gen_fn1_String_Int_new(starved, &starvings, &starving) == GENG_OK, "a host function that starves malloc");
    CHECK(gen_measure(starving, string("four"), &i) == GENG_OK && i == 9 && starvings == 2, "out of memory lending a young String's bytes inside a host function is a status");
    CHECK(gen_item(6, &item) == GENG_OK && gen_fn1_Int_Int_new(reads_inside, &item, &inside) == GENG_OK, "reads_inside");
    CHECK(gen_applyTwice(inside, 1, &i) == GENG_OK && i == 13, "a host function reads a Named's tag and fields");

    /* D636: a fork while another thread's call is suspended in a host
     * function: the call is lost to the child, which is GENG_UNUSABLE. */
    geng_status waited = GENG_CRASH;
    pthread_t waiter;
    char byte = 0;
    CHECK(pipe(entered) == 0 && pipe(let_go) == 0, "pipes");
    CHECK(pthread_create(&waiter, NULL, calls_waits, &waited) == 0, "a thread calling a host function that waits");
    CHECK(read(entered[0], &byte, 1) == 1, "the host function entered");
    pid_t child = fork();
    if (child == 0) {
        alarm(20);
        const char *m;
        size_t n;
        int ok = gen_add1(1, &i) == GENG_UNUSABLE;
        gen_last_error(&m, &n);
        _exit(ok && memmem(m, n, "forked", 6) != NULL ? 0 : 1);
    }
    int how;
    CHECK(waitpid(child, &how, 0) == child && WIFEXITED(how) && WEXITSTATUS(how) == 0, "a child forked while another thread's call is in a host function is GENG_UNUSABLE");
    CHECK(write(let_go[1], &byte, 1) == 1 && read(entered[0], &byte, 1) == 1 && write(let_go[1], &byte, 1) == 1, "the host function let go");
    void *joined;
    CHECK(pthread_join(waiter, &joined) == 0 && joined == NULL && waited == GENG_OK, "the parent's suspended call answers");
    CHECK(gen_add1(1, &i) == GENG_OK && i == 2, "the parent after the fork");

    /* D636: a fork from inside a host function: the child has the call. */
    int forked = 0;
    geng_handle forker = 0;
    parent = getpid();
    CHECK(gen_fn1_Int_Int_new(forks, &forked, &forker) == GENG_OK, "a host function that forks");
    geng_status s = gen_applyTwice(forker, 5, &i);
    if (getpid() != parent) _exit(s == GENG_OK && i == 20 && gen_add1(1, &i) == GENG_OK && i == 2 ? 0 : 1);
    CHECK(s == GENG_OK && i == 20 && forked == 2, "a fork from inside a host function: the child went on with the call");

    printf(failed ? "%d failed\n" : "ok\n", failed);
    return failed != 0;
}
