/* post_thread.c's sleep and signals on Windows. */

#include <stdint.h>
#include <windows.h>

void post_thread_sleep(int32_t ms) { Sleep((DWORD) ms); }

/* Windows has no signal masks: a console's control event runs its handler on
 * a thread the system starts for it, never on a thread of the program's, so
 * a row's thread is never where one arrives (geng-lang D1077). */
int32_t post_thread_signals_blocked(void) { return 1; }
