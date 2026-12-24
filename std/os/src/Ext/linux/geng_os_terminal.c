/* `Os.Terminal`'s rows (geng-lang docs/m4-terminal.md §TU13, Dgmk116): the
 * program's own terminal, standard input and output, made raw and put back.
 *
 * The restore is the runtime's, since no Geng code runs at most endings: a
 * `Task.finally` around `exitWithCode` does not (§TU13.2, measured). It is
 * `restore_now`, which writes the restore bytes the program last set to
 * standard output and puts back the termios found when the terminal was first
 * made raw. It is async-signal-safe (`write`, `tcsetattr`), and it is called
 *
 *   - from `atexit`, for a return from `main`, `exit`, `exitWithCode` and a
 *     crash, all of which end through exit(3);
 *   - from `geng_dying`, which `geng_sys_die` calls before `_exit`, for an
 *     exhausted stack;
 *   - from a handler for `SIGTERM`, `SIGHUP`, `SIGINT` and `SIGQUIT` while the
 *     terminal is raw, which then gives the signal its default and raises it
 *     again, so the program still ends by it. A listener in `Os.Signal` holds
 *     the signal instead while it listens, and gives the handler back when it
 *     stops (`geng_os_signal_fallback`). A signal the program was started with
 *     ignored, as `nohup` ignores `SIGHUP`, stays ignored;
 *   - and, for `SIGTSTP` while the terminal is raw and nobody listens, before
 *     the process stops itself; when it is continued, the terminal is made raw
 *     again.
 *
 * `SIGKILL` ends the program with nothing run, and so does a crash of the
 * runtime's own: no program can restore then.
 *
 * The bytes are copied into memory of this file's own, outside the heap, so a
 * signal handler can write them whatever the collector is doing. They are
 * swapped with those signals blocked on the program's thread, the only thread
 * that takes them (`geng_main` blocks every signal on its own, D895). */

#define _GNU_SOURCE

#include <errno.h>
#include <pthread.h>
#include <signal.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <termios.h>
#include <unistd.h>

#include "geng_os.h"

static struct termios found;
static int have_found;
static volatile sig_atomic_t is_raw;
static struct termios raw_termios;

static uint8_t *volatile restore_bytes;
static volatile size_t restore_length;

static int exit_registered;

/* The signals whose default would end the program while it is raw, and the
 * one that would stop it. */
static const int ending_signals[] = {SIGTERM, SIGHUP, SIGINT, SIGQUIT};
#define ENDING_COUNT ((int) (sizeof ending_signals / sizeof ending_signals[0]))
static struct sigaction ending_before[ENDING_COUNT];
static int ending_handled[ENDING_COUNT];
static struct sigaction stop_before;
static int stop_handled;

static void write_all(int fd, const uint8_t *data, size_t n) {
    while (n > 0) {
        ssize_t written = write(fd, data, n);
        if (written < 0) {
            if (errno == EINTR) continue;
            return;
        }
        data += written;
        n -= (size_t) written;
    }
}

static void restore_now(void) {
    int saved = errno;
    uint8_t *bytes = restore_bytes;
    size_t n = restore_length;
    if (bytes != NULL && n > 0) write_all(1, bytes, n);
    if (is_raw && have_found) tcsetattr(0, TCSANOW, &found);
    errno = saved;
}

static void at_exit(void) { restore_now(); }

static void register_exit(void) {
    if (exit_registered) return;
    exit_registered = 1;
    atexit(at_exit);
    geng_dying = restore_now;
}

static void ending(int signo) {
    restore_now();
    struct sigaction dfl;
    memset(&dfl, 0, sizeof dfl);
    dfl.sa_handler = SIG_DFL;
    sigemptyset(&dfl.sa_mask);
    sigaction(signo, &dfl, NULL);
    /* blocked while this handler runs, so it is taken, by its default, as
     * soon as the handler returns */
    raise(signo);
}

static void stopping(int signo) {
    (void) signo;
    int saved = errno;
    restore_now();
    /* to this thread, not the process (`raise`, not `kill`): a signal for the
     * process may be taken by another thread while this one runs on, and it
     * made the terminal raw again before the stop, so the shell's cooked
     * modes stood after `fg` (§TU26). SIGSTOP cannot be blocked, so this
     * thread stops before `raise` returns, and runs on only when continued. */
    raise(SIGSTOP);
    /* continued */
    if (is_raw) tcsetattr(0, TCSANOW, &raw_termios);
    errno = saved;
}

static void handle(int signo, void (*handler)(int), struct sigaction *was, int *handled) {
    struct sigaction now;
    memset(&now, 0, sizeof now);
    now.sa_handler = handler;
    sigfillset(&now.sa_mask);
    now.sa_flags = SA_RESTART;
    struct sigaction current;
    geng_os_signal_fallback(signo, &now, &current);
    if (current.sa_handler == SIG_IGN) {
        /* started ignored: it stays so */
        geng_os_signal_fallback(signo, &current, NULL);
        *handled = 0;
        return;
    }
    *was = current;
    *handled = 1;
}

static void unhandle(int signo, struct sigaction *was, int *handled) {
    if (!*handled) return;
    geng_os_signal_fallback(signo, was, NULL);
    *handled = 0;
}

/* The ending signals and `SIGTSTP`, blocked on this thread around a change
 * of what a handler reads. */
static void block_ours(sigset_t *previous) {
    sigset_t set;
    sigemptyset(&set);
    for (int i = 0; i < ENDING_COUNT; i++) sigaddset(&set, ending_signals[i]);
    sigaddset(&set, SIGTSTP);
    pthread_sigmask(SIG_BLOCK, &set, previous);
}

int32_t geng_os_terminal_packed_size(void) {
    struct winsize size;
    if (ioctl(1, TIOCGWINSZ, &size) != 0) return 0;
    int32_t columns = size.ws_col > 32767 ? 32767 : size.ws_col;
    int32_t rows = size.ws_row > 32767 ? 32767 : size.ws_row;
    return columns * 65536 + rows;
}

geng_cancel geng_os_terminal_is(geng_wait *wait) {
    return geng_os_succeed(wait, geng_slot_I4(isatty(0) && isatty(1) ? 1 : 0));
}

geng_cancel geng_os_terminal_size(geng_wait *wait) {
    return geng_os_succeed(wait, geng_slot_I4(geng_os_terminal_packed_size()));
}

geng_cancel geng_os_terminal_make_raw(geng_wait *wait) {
    if (!have_found) {
        if (tcgetattr(0, &found) != 0) return geng_os_fail(wait, errno);
        have_found = 1;
    }
    struct termios raw = found;
    cfmakeraw(&raw);
    raw.c_cc[VMIN] = 1;
    raw.c_cc[VTIME] = 0;
    sigset_t previous;
    block_ours(&previous);
    if (tcsetattr(0, TCSANOW, &raw) != 0) {
        int error = errno;
        pthread_sigmask(SIG_SETMASK, &previous, NULL);
        return geng_os_fail(wait, error);
    }
    raw_termios = raw;
    if (!is_raw) {
        for (int i = 0; i < ENDING_COUNT; i++) handle(ending_signals[i], ending, &ending_before[i], &ending_handled[i]);
        handle(SIGTSTP, stopping, &stop_before, &stop_handled);
    }
    is_raw = 1;
    register_exit();
    pthread_sigmask(SIG_SETMASK, &previous, NULL);
    return geng_os_succeed(wait, geng_slot_U(0));
}

geng_cancel geng_os_terminal_restore(geng_wait *wait) {
    sigset_t previous;
    block_ours(&previous);
    if (is_raw) {
        if (have_found) tcsetattr(0, TCSANOW, &found);
        is_raw = 0;
        for (int i = 0; i < ENDING_COUNT; i++) unhandle(ending_signals[i], &ending_before[i], &ending_handled[i]);
        unhandle(SIGTSTP, &stop_before, &stop_handled);
    }
    pthread_sigmask(SIG_SETMASK, &previous, NULL);
    return geng_os_succeed(wait, geng_slot_U(0));
}

geng_cancel geng_os_terminal_set_restore_bytes(void *bytes, geng_wait *wait) {
    geng_bytes *b = bytes;
    size_t n = b->length > 0 ? (size_t) b->length : 0;
    uint8_t *copy = NULL;
    if (n > 0) {
        copy = malloc(n);
        if (copy == NULL) geng_crash("out of memory for the terminal's restore bytes");
        memcpy(copy, b->data, n);
    }
    sigset_t previous;
    block_ours(&previous);
    uint8_t *old = restore_bytes;
    restore_bytes = copy;
    restore_length = n;
    register_exit();
    pthread_sigmask(SIG_SETMASK, &previous, NULL);
    free(old);
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* Restore, stop the whole process as `SIGTSTP`'s default would, and when it is
 * continued make the terminal raw again if it was. */
geng_cancel geng_os_terminal_suspend(geng_wait *wait) {
    sigset_t previous;
    block_ours(&previous);
    restore_now();
    /* this thread's own, as `stopping`'s is */
    raise(SIGSTOP);
    if (is_raw) tcsetattr(0, TCSANOW, &raw_termios);
    pthread_sigmask(SIG_SETMASK, &previous, NULL);
    return geng_os_succeed(wait, geng_slot_U(0));
}
