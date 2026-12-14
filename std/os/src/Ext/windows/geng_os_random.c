/* `Os.Random`'s row on Windows (geng-lang docs/m4-puritty.md §VA66,
 * Dnene41): `n` bytes from the system's generator, through the UCRT's
 * `rand_s`, which asks the generator `BCryptGenRandom` does and needs no
 * library linked, four at a time. A failure fails the row at once
 * (m3-os.md §OS47): it was asked again without end, on the scheduler's
 * thread, and a key's maker must not hide that it has no randomness. */

#define _CRT_RAND_S

#include <stdlib.h>

#include "geng_os.h"

geng_cancel geng_os_random_bytes(int32_t n, geng_wait *wait) {
    if (n < 0) return geng_os_fail(wait, ERROR_INVALID_PARAMETER);
    geng_bytes *b = geng_os_bytes_alloc((size_t) n);
    for (int32_t i = 0; i < n; i += 4) {
        unsigned int word = 0;
        if (rand_s(&word) != 0) return geng_os_fail(wait, GENG_OS_NO_RANDOM);
        int32_t take = n - i < 4 ? n - i : 4;
        memcpy(b->data + i, &word, (size_t) take);
    }
    return geng_os_succeed(wait, geng_slot_P(b));
}
