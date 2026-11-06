/* post_thread.c's sleep and signal mask on Linux. */

#define _GNU_SOURCE
#include <errno.h>
#include <pthread.h>
#include <signal.h>
#include <stdint.h>
#include <time.h>

void post_thread_sleep(int32_t ms) {
    struct timespec t = {ms / 1000, (long) (ms % 1000) * 1000000L};
    while (nanosleep(&t, &t) != 0 && errno == EINTR) {
    }
}

/* Whether this thread blocks SIGTERM and SIGUSR1, which the program has not
 * listened for, and not SIGSEGV. */
int32_t post_thread_signals_blocked(void) {
    sigset_t mask;
    pthread_sigmask(SIG_BLOCK, NULL, &mask);
    return sigismember(&mask, SIGTERM) && sigismember(&mask, SIGUSR1) && !sigismember(&mask, SIGSEGV);
}
