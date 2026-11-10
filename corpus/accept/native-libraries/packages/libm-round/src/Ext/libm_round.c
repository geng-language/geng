/* `LibmRound`: libm's cbrt and hypot, which this package's [native] table
 * links as a system library (geng-lang Dnene36). */

#include "geng.h"

#include <math.h>

geng_cancel libm_round_cbrt(int32_t n, geng_wait *wait) {
    geng_succeed(wait, geng_slot_I4((int32_t) lround(cbrt((double) n))));
    return (geng_cancel) {0};
}

geng_cancel libm_round_hypot(int32_t a, int32_t b, geng_wait *wait) {
    geng_succeed(wait, geng_slot_I4((int32_t) lround(hypot((double) a, (double) b))));
    return (geng_cancel) {0};
}
