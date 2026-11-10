/* `Os.Random`'s row on Windows (geng-lang docs/m4-puritty.md §VA66,
 * Dnene41): `n` bytes from the system's generator, through the UCRT's
 * `rand_s`, which asks the generator `BCryptGenRandom` does and needs no
 * library linked, four at a time. */

#define _CRT_RAND_S

#include <stdlib.h>

#include "geng_os.h"

geng_cancel geng_os_random_bytes(int32_t n, geng_wait *wait) {
    if (n < 0) return geng_os_fail(wait, ERROR_INVALID_PARAMETER);
    geng_bytes *b = geng_os_bytes_alloc((size_t) n);
    for (int32_t i = 0; i < n; i += 4) {
        unsigned int word = 0;
        while (rand_s(&word) != 0) {
        }
        int32_t take = n - i < 4 ? n - i : 4;
        memcpy(b->data + i, &word, (size_t) take);
    }
    return geng_os_succeed(wait, geng_slot_P(b));
}
