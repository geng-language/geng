/* A C host for the generated library (bench/embed/generated, docs/m3-embed.md §EM17): every export, every status. */
#include "gen.h"

#include <stdio.h>
#include <string.h>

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

    printf(failed ? "%d failed\n" : "ok\n", failed);
    return failed != 0;
}
