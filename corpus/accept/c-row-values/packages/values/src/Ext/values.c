/* The rows of Values: geng.h's helpers for String, Bytes and Array
 * (Dnene147), geng_rows.h's makers for Maybe (Dnene146), and a resource. */
#include <stdlib.h>
#include <string.h>

#include "geng.h"
#include "geng_rows.h"

void *values_shout(void *s) {
    int32_t n = geng_bytes_length(s);
    const uint8_t *p = geng_bytes_data(s);
    uint8_t *out = malloc(n > 0 ? (size_t) n : 1);
    for (int32_t i = 0; i < n; i++) out[i] = p[i] >= 'a' && p[i] <= 'z' ? (uint8_t) (p[i] - 32) : p[i];
    /* Upper-casing ASCII letters keeps UTF-8 valid, so no check is needed. */
    void *r = geng_string_from_utf8_trusted(out, (size_t) n);
    free(out);
    return r;
}

void *values_decode(void *b) {
    void *s = geng_string_from_utf8(geng_bytes_data(b), (size_t) geng_bytes_length(b));
    return s == NULL ? geng_Maybe_String_Nothing_new() : geng_Maybe_String_Just_new(s);
}

void *values_words(void *s) {
    /* Copied first: making each word may move `s`. */
    int32_t n = geng_bytes_length(s);
    char *text = malloc(n > 0 ? (size_t) n : 1);
    memcpy(text, geng_bytes_data(s), (size_t) n);
    int32_t count = 0;
    for (int32_t i = 0; i < n; i++)
        if (text[i] != ' ' && (i == 0 || text[i - 1] == ' ')) count++;
    void *array = geng_array_of_pointers(count);
    int32_t k = 0;
    for (int32_t i = 0; i < n;) {
        if (text[i] == ' ') { i++; continue; }
        int32_t j = i;
        while (j < n && text[j] != ' ') j++;
        geng_array_set_pointer(array, k++, geng_string_from_utf8_trusted(text + i, (size_t) (j - i)));
        i = j;
    }
    free(text);
    return array;
}

void *values_squares(int32_t n) {
    void *array = geng_array_of(n < 0 ? 0 : n, sizeof(int32_t));
    int32_t *items = geng_array_items(array);
    for (int32_t i = 0; i < n; i++) items[i] = (i + 1) * (i + 1);
    return array;
}

double values_sum(void *array) {
    const double *items = geng_array_items(array);
    double total = 0;
    for (int32_t i = 0; i < geng_array_length(array); i++) total += items[i];
    return total;
}

void *values_reverse(void *b) {
    int32_t n = geng_bytes_length(b);
    uint8_t *out = malloc(n > 0 ? (size_t) n : 1);
    for (int32_t i = 0; i < n; i++) out[i] = geng_bytes_data(b)[n - 1 - i];
    void *r = geng_bytes_from(out, (size_t) n);
    free(out);
    return r;
}

/* THE RESOURCE. The counter is malloc's, which no collector sees. Geng holds
 * a box the collector does own, allocated atomic since the pointer in it is
 * not one of the collector's: when Geng drops the box, the collector frees
 * it, and a counter not closed first is leaked, never freed twice. Closing
 * frees the counter and empties the box, so a use after it fails rather than
 * reading freed memory. */
typedef struct counter { int32_t next; } counter;
typedef struct counter_box { counter *c; } counter_box;

static int32_t live_counters = 0;

geng_cancel values_open(int32_t start, geng_wait *wait) {
    counter *c = malloc(sizeof *c);
    c->next = start;
    live_counters++;
    counter_box *box = geng_alloc_atomic(sizeof *box, GENG_HEADER_RAW(sizeof *box));
    box->c = c;
    geng_succeed(wait, geng_slot_P(box));
    return (geng_cancel) {0};
}

geng_cancel values_bump(void *handle, geng_wait *wait) {
    counter_box *box = handle;
    if (box->c == NULL) {
        geng_fail(wait, geng_slot_P(geng_string_from_utf8_trusted("closed", 6)));
    } else {
        geng_succeed(wait, geng_slot_I4(box->c->next++));
    }
    return (geng_cancel) {0};
}

geng_cancel values_close(void *handle, geng_wait *wait) {
    counter_box *box = handle;
    if (box->c != NULL) {
        free(box->c);
        box->c = NULL;
        live_counters--;
    }
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}

geng_cancel values_live(geng_wait *wait) {
    geng_succeed(wait, geng_slot_I4(live_counters));
    return (geng_cancel) {0};
}

/* A pointer the row answers as it is. The collectors copy and free only
 * what they allocated, and a pointer outside their memory is left alone, so
 * this one is the row's to keep or free; nothing here frees it. */
geng_cancel values_raw(int32_t n, geng_wait *wait) {
    int32_t *p = malloc(sizeof *p);
    *p = n;
    geng_succeed(wait, geng_slot_P(p));
    return (geng_cancel) {0};
}

int32_t values_raw_value(void *handle) { return *(int32_t *) handle; }
