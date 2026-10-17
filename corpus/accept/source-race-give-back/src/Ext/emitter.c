/* The host side of the case, as `Emitter.js` is: each row settles or emits
 * in one call, so the scheduler sees both before either runs. */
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

geng_cancel emitter_burst(void *events, void *value, geng_wait *wait) {
    geng_source_emit(events, geng_slot_P(value));
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}

geng_cancel emitter_shut(void *events, geng_wait *wait) {
    geng_source_shut(events);
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}

/* The deadline's process is woken first and the reader second. */
geng_cancel emitter_failThenEmit(void *events, void *value, geng_wait *wait) {
    geng_fail(wait, geng_slot_P(text("deadline", 8)));
    geng_source_emit(events, geng_slot_P(value));
    return (geng_cancel) {0};
}

/* The reader is woken first and reads the event before the deadline. */
geng_cancel emitter_emitThenFail(void *events, void *value, geng_wait *wait) {
    geng_source_emit(events, geng_slot_P(value));
    geng_fail(wait, geng_slot_P(text("deadline", 8)));
    return (geng_cancel) {0};
}
