/* A value of the wrong shape, which must not reach the program: an `Int`
 * emitted into a `Source String`. */
#include "geng.h"

geng_cancel emitter_wrongType(void *events, geng_wait *wait) {
    geng_source_emit(events, geng_slot_I4(42));
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}
