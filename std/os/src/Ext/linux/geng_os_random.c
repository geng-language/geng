/* `Os.Random`'s row on Linux (geng-lang docs/m4-puritty.md §VA66, Dnene41):
 * `n` bytes from getrandom(2), the kernel's generator, which once seeded
 * never blocks. A read cut short by a signal, or one longer than the call
 * gives at once, is made again for the rest. */

#include <sys/random.h>

#include "geng_os.h"

geng_cancel geng_os_random_bytes(int32_t n, geng_wait *wait) {
    if (n < 0) return geng_os_fail(wait, EINVAL);
    geng_bytes *b = geng_os_bytes_alloc((size_t) n);
    size_t got = 0;
    while (got < (size_t) n) {
        ssize_t r = getrandom(b->data + got, (size_t) n - got, 0);
        if (r < 0) {
            if (errno == EINTR) continue;
            return geng_os_fail(wait, errno);
        }
        got += (size_t) r;
    }
    return geng_os_succeed(wait, geng_slot_P(b));
}
