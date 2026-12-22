/* `Os.Terminal`'s rows on Windows (geng-lang docs/m4-terminal.md §TU13,
 * Dgmk116): not yet. `initialize` answers `Nothing`, so no program holds the
 * permission the other rows take; they answer as a terminal that is not raw
 * would, and listening for its size fails with `ERROR_NOT_SUPPORTED`. The
 * console's raw mode (`SetConsoleMode`, `ENABLE_VIRTUAL_TERMINAL_INPUT`) and
 * its size events come with Windows' own release (releasing.md §RL11). */

#include "geng_os.h"

geng_cancel geng_os_terminal_is(geng_wait *wait) { return geng_os_succeed(wait, geng_slot_I4(0)); }

geng_cancel geng_os_terminal_size(geng_wait *wait) { return geng_os_succeed(wait, geng_slot_I4(0)); }

geng_cancel geng_os_terminal_make_raw(geng_wait *wait) { return geng_os_fail(wait, ERROR_NOT_SUPPORTED); }

geng_cancel geng_os_terminal_restore(geng_wait *wait) { return geng_os_succeed(wait, geng_slot_U(0)); }

geng_cancel geng_os_terminal_set_restore_bytes(void *bytes, geng_wait *wait) {
    (void) bytes;
    return geng_os_succeed(wait, geng_slot_U(0));
}

geng_cancel geng_os_terminal_suspend(geng_wait *wait) { return geng_os_succeed(wait, geng_slot_U(0)); }

geng_cancel geng_os_signal_listen_resize(void *source, void *build, void *adapter, geng_wait *wait) {
    (void) source;
    (void) build;
    (void) adapter;
    return geng_os_fail(wait, ERROR_NOT_SUPPORTED);
}
