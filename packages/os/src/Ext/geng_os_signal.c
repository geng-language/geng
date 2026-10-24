/* `Os.Signal`'s rows (geng-lang docs/m4-visiterm.md §VA5, D896).
 *
 * A signal some listener listens for is blocked on the program's thread and
 * read from one signalfd, which the scheduler's poll waits on. `geng_main`'s
 * thread blocks every signal a process is sent (D895), so the program's thread
 * is the only one the kernel could hand it to, and blocked there it stays
 * pending until the signalfd is read. A signal nobody listens for any more is
 * unblocked again, after anything pending is read and delivered.
 *
 * The listeners are a list held from a static, in Boehm's old generation, as
 * `geng_alloc_old` says a runtime object a static holds should be. One whose
 * source was closed or that was stopped is dropped from the list. */

#define _GNU_SOURCE

#include <errno.h>
#include <poll.h>
#include <pthread.h>
#include <signal.h>
#include <sys/signalfd.h>
#include <unistd.h>

#include "geng.h"

typedef struct listener {
    void *source;
    void *build;
    void *adapter;
    struct listener *next;
    uint32_t set;
    int32_t stopped;
} listener;

static listener *listeners;
static int signal_fd = -1;
static geng_io *watching;
static uint32_t blocked;

static sigset_t set_of(uint32_t bits) {
    sigset_t set;
    sigemptyset(&set);
    for (int n = 1; n < 32; n++)
        if (bits & ((uint32_t) 1 << n)) sigaddset(&set, n);
    return set;
}

static uint32_t wanted(void) {
    uint32_t bits = 0;
    for (listener *l = listeners; l != NULL; l = l->next)
        if (!l->stopped) bits |= l->set;
    return bits;
}

/* Every signal pending on the signalfd, to each listener for it. A listener
 * whose source is closed is stopped. */
static void deliver(void) {
    if (signal_fd < 0) return;
    for (;;) {
        struct signalfd_siginfo info;
        ssize_t n = read(signal_fd, &info, sizeof info);
        if (n < 0 && errno == EINTR) continue;
        if (n != (ssize_t) sizeof info) return;
        uint32_t bit = info.ssi_signo < 32 ? (uint32_t) 1 << info.ssi_signo : 0;
        for (listener *l = listeners; l != NULL; l = l->next) {
            if (l->stopped || !(l->set & bit)) continue;
            geng_slot msg = geng_call(l->build, l->adapter, (geng_slot[]) {geng_slot_I4((int32_t) info.ssi_signo)});
            if (!geng_source_emit(l->source, msg)) l->stopped = 1;
        }
    }
}

static void prune(void) {
    listener **at = &listeners;
    while (*at != NULL) {
        if ((*at)->stopped) *at = (*at)->next;
        else at = &(*at)->next;
    }
}

static void readable(void *env, short revents);

/* Blocks and reads what the listeners want, and gives back what they no
 * longer do. Answers 0, or errno when the signalfd cannot be made, with
 * nothing changed. */
static int update(void) {
    uint32_t want = wanted();
    uint32_t given_back = blocked & ~want;
    if (given_back) deliver();
    prune();
    want = wanted();
    given_back = blocked & ~want;
    uint32_t taken = want & ~blocked;
    if (want != 0) {
        sigset_t set = set_of(want);
        if (taken) pthread_sigmask(SIG_BLOCK, &set, NULL);
        int fd = signalfd(signal_fd, &set, SFD_NONBLOCK | SFD_CLOEXEC);
        if (fd < 0) {
            int error = errno;
            if (taken) {
                sigset_t undo = set_of(taken);
                pthread_sigmask(SIG_UNBLOCK, &undo, NULL);
            }
            return error;
        }
        signal_fd = fd;
        if (watching == NULL) watching = geng_io_wait(signal_fd, POLLIN, readable, NULL);
    } else if (signal_fd >= 0) {
        if (watching != NULL) geng_io_cancel(watching);
        watching = NULL;
        close(signal_fd);
        signal_fd = -1;
    }
    if (given_back) {
        sigset_t set = set_of(given_back);
        pthread_sigmask(SIG_UNBLOCK, &set, NULL);
    }
    blocked = want;
    return 0;
}

static void readable(void *env, short revents) {
    (void) env;
    (void) revents;
    watching = NULL;
    deliver();
    update();
}

geng_cancel geng_os_signal_listen(int32_t set, void *source, void *build, void *adapter, geng_wait *wait) {
    listener *l = geng_alloc_old(sizeof *l, GENG_HEADER_WORDS(listener) | GENG_HEADER_POINTER(listener, source) |
                                                GENG_HEADER_POINTER(listener, build) |
                                                GENG_HEADER_POINTER(listener, next));
    l->source = source;
    geng_write_barrier(l, &l->source, source);
    l->build = build;
    geng_write_barrier(l, &l->build, build);
    l->adapter = adapter;
    l->set = (uint32_t) set;
    l->stopped = 0;
    l->next = listeners;
    geng_write_barrier(l, &l->next, listeners);
    listeners = l;
    int error = update();
    if (error != 0) {
        l->stopped = 1;
        prune();
        geng_fail(wait, geng_slot_I4(error));
    } else {
        geng_succeed(wait, geng_slot_P(l));
    }
    return (geng_cancel) {0};
}

geng_cancel geng_os_signal_stop(void *handle, geng_wait *wait) {
    listener *l = handle;
    if (!l->stopped) {
        l->stopped = 1;
        update();
    }
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}
