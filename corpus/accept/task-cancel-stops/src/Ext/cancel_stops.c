/* Waits that end only when `wake` ends them, as `CancelStops.js`'s do. */
#include "geng.h"

/* The program's statics, which every collection scans (ffi.md F4). */
static geng_wait *parked[64];
static int count;

static void push(geng_wait *wait) {
    if (count == 64) geng_crash("cancel_stops: too many parked");
    parked[count++] = wait;
}

/* No cancel, as most of the tree's task externs have none: a cancelled
 * caller is still parked, and `wake` still answers it, which is dropped. */
geng_cancel cancel_stops_park(void *label, geng_wait *wait) {
    (void) label;
    push(wait);
    return (geng_cancel) {0};
}

static geng_task *unpark(void *env) {
    for (int k = 0; k < count; k++) {
        if (parked[k] == env) {
            for (int j = k + 1; j < count; j++) parked[j - 1] = parked[j];
            count--;
            break;
        }
    }
    return NULL;
}

/* No arguments, so on JavaScript one scheduler node for the program; its
 * cancel takes this run's wait out. */
geng_cancel cancel_stops_parkShared(geng_wait *wait) {
    push(wait);
    return (geng_cancel) {unpark, wait};
}

/* Answers everything still parked, and how many that was. */
geng_cancel cancel_stops_wake(geng_wait *wait) {
    int n = count;
    count = 0;
    for (int k = 0; k < n; k++) {
        geng_wait *w = parked[k];
        parked[k] = NULL;
        geng_succeed(w, geng_slot_U(0));
    }
    geng_succeed(wait, geng_slot_I4(n));
    return (geng_cancel) {0};
}
