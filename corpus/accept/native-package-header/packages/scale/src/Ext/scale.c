/* `Scale`: scale_by, which other packages' C calls through scale.h, and
 * the one row of its own (geng-lang Dnene38). */

#include "geng.h"
#include "scale.h"

int32_t scale_by(int32_t n) { return n * SCALE_FACTOR; }

geng_cancel scale_factor(geng_wait *wait) {
    geng_succeed(wait, geng_slot_I4(SCALE_FACTOR + 1));
    return (geng_cancel) {0};
}
