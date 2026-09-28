/* `Os`'s rows (geng-lang docs/m3-native.md §NA27): D193's convention in C, as
 * `core`'s are, answering at once with nothing to cancel. */

#include "geng.h"

geng_cancel geng_os_setExitCode(int32_t code, geng_wait *wait) {
    geng_set_exit_status(code);
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}
