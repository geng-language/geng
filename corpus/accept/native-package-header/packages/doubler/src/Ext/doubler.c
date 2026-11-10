/* `Doubler`: its row calls scale_by, which the package `scale` defines and
 * declares in its src/Ext/include/scale.h (geng-lang Dnene38). */

#include "geng.h"
#include "scale.h"

geng_cancel doubler_scaled(int32_t n, geng_wait *wait) {
    geng_succeed(wait, geng_slot_I4(scale_by(n)));
    return (geng_cancel) {0};
}
