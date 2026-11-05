/* A thread's sleep on Linux. */

#define _DEFAULT_SOURCE

#include <errno.h>
#include <stdint.h>
#include <time.h>

void threads_sleep(int32_t ms) {
    struct timespec t = {ms / 1000, (long) (ms % 1000) * 1000000L};
    while (nanosleep(&t, &t) != 0 && errno == EINTR) {
    }
}
