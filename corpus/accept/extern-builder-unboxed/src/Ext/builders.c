/* A case's own rows handed a Geng function (D757): each function is followed
 * by the adapter for the shapes its use calls it at, and answers a slot of
 * whatever shape that is. */
#include "geng.h"

geng_cancel builders_seven(void *build, void *adapter, geng_wait *wait) {
    geng_succeed(wait, geng_call(build, adapter, (geng_slot[]) {geng_slot_I8(7)}));
    return (geng_cancel) {0};
}

geng_cancel builders_pair(void *build, void *adapter, geng_wait *wait) {
    geng_slot both[2] = {geng_slot_I8(3), geng_slot_I8(4)};
    geng_succeed(wait, geng_call(build, adapter, both));
    return (geng_cancel) {0};
}
