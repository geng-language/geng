/* The host side of D71's mailbox, as `Emitter.js` is: a row is handed the
 * source and may emit into it and close it (ffi.md F4), and nothing else. */
#include <stdio.h>
#include <string.h>

#include "geng.h"

/* A Geng `String` of `n` bytes from `s`, as `core`'s Time row makes one. */
static void *text(const char *s, size_t n) {
    geng_bytes *b = geng_alloc(sizeof *b + n, GENG_HEADER_BYTES(sizeof *b + n));
    b->length = (int32_t) n;
    b->pad = 0;
    b->data = (uint8_t *) (b + 1);
    b->buffer = NULL;
    b->block = NULL;
    memcpy(b->data, s, n);
    return b;
}

geng_cancel emitter_burst(void *events, void *label, int32_t count, geng_wait *wait) {
    geng_bytes *l = label;
    for (int32_t i = 0; i < count; i++) {
        char buf[64];
        int n = snprintf(buf, sizeof buf, "%.*s%d", (int) l->length, (const char *) l->data, (int) i);
        geng_source_emit(events, geng_slot_P(text(buf, (size_t) n)));
    }
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}

typedef struct {
    void *source;
    void *value;
} pending;

static void fire(void *env) {
    pending *p = env;
    geng_source_emit(p->source, geng_slot_P(p->value));
}

/* Emits after the reader has already parked on `next`, which is the path
 * every real subscription takes. */
geng_cancel emitter_later(void *events, void *value, geng_wait *wait) {
    pending *p = geng_alloc(sizeof *p, GENG_HEADER_WORDS(pending) | GENG_HEADER_POINTER(pending, source) |
                                           GENG_HEADER_POINTER(pending, value));
    p->source = events;
    p->value = value;
    geng_timer_start(1, fire, p);
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}

geng_cancel emitter_shut(void *events, geng_wait *wait) {
    geng_source_shut(events);
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}

/* An event emitted after the source was closed must not reach the program. */
geng_cancel emitter_afterClose(void *events, geng_wait *wait) {
    geng_source_shut(events);
    geng_source_emit(events, geng_slot_P(text("ignored", 7)));
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}
