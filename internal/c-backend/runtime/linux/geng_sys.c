/* What the runtime asks of Linux (`geng_sys.h`, geng-lang docs/m4-windows.md
 * §WN14): the nursery's reservation, the statics, the program's thread and
 * its stack's guard (D489), and the loop's wait in ppoll(2) (D527), its posts'
 * eventfd (D897) and the threads a row starts. Moved here from `geng.c` and
 * `geng_rt.c` as they were.
 *
 * D489: the program runs on one thread `GC_pthread_create` makes, with a 1 GiB
 * stack and a 1 MiB guard page, which `main` waits for. The thread has its own
 * `sigaltstack` and a `SIGSEGV`/`SIGBUS` handler: a fault inside the guard is
 * the stack exhausted, a crash like any other, its message written with
 * `write(2)` and exit 1; any other fault takes its default action. */

#define _GNU_SOURCE
#ifndef GENG_LIBRARY
#define GC_THREADS
#endif

#include "geng.h"
#include "geng_sys.h"

#include <errno.h>
#include <gc.h>
#include <link.h>
#include <poll.h>
#include <pthread.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/eventfd.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

/* ---- MEMORY ---------------------------------------------------------------- */

void *geng_sys_reserve(size_t bytes, int commit) {
    (void) commit;
    void *at = mmap(NULL, bytes, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    return at == MAP_FAILED ? NULL : at;
}

void geng_sys_commit(void *at, size_t bytes) {
    (void) at;
    (void) bytes;
}

typedef struct {
    const void *inside;
    void (*each)(uintptr_t low, uintptr_t high);
} statics_query;

static int program_statics(struct dl_phdr_info *info, size_t size, void *data) {
    (void) size;
    statics_query *q = data;
    int ours = 0;
    for (int i = 0; i < info->dlpi_phnum; i++) {
        const ElfW(Phdr) *ph = &info->dlpi_phdr[i];
        uintptr_t low = info->dlpi_addr + ph->p_vaddr;
        if (ph->p_type == PT_LOAD && (uintptr_t) q->inside >= low && (uintptr_t) q->inside < low + ph->p_memsz) ours = 1;
    }
    if (!ours) return 0;
    for (int i = 0; i < info->dlpi_phnum; i++) {
        const ElfW(Phdr) *ph = &info->dlpi_phdr[i];
        if (ph->p_type != PT_LOAD || !(ph->p_flags & PF_W)) continue;
        uintptr_t low = info->dlpi_addr + ph->p_vaddr;
        q->each(low, low + ph->p_memsz);
    }
    return 1;
}

void geng_sys_statics(const void *inside, void (*each)(uintptr_t low, uintptr_t high)) {
    statics_query q = {inside, each};
    dl_iterate_phdr(program_statics, &q);
}

uint64_t geng_sys_clock_ns(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t) t.tv_sec * 1000000000u + (uint64_t) t.tv_nsec;
}

double geng_now_monotonic(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double) t.tv_sec * 1000.0 + (double) t.tv_nsec / 1e6;
}

int64_t geng_now_wall(void) {
    struct timespec t;
    clock_gettime(CLOCK_REALTIME, &t);
    return (int64_t) t.tv_sec * 1000 + t.tv_nsec / 1000000;
}

void (*geng_dying)(void) = NULL;

_Noreturn void geng_sys_die(const char *message, size_t length) {
    if (geng_dying != NULL) geng_dying();
    ssize_t ignored = write(2, message, length);
    (void) ignored;
    _exit(1);
}

void geng_sys_stack_recovered(char *low, char *below) {
    if (below > low) madvise(low, (size_t) (below - low), MADV_DONTNEED);
}

/* ---- THE PROGRAM'S THREAD (D489) ------------------------------------------- */

#ifndef GENG_LIBRARY

#define GENG_STACK ((size_t) 1 << 30)
#define GENG_GUARD ((size_t) 1 << 20)

static char *guard_low, *guard_high;

static void on_fault(int sig, siginfo_t *info, void *context) {
    (void) context;
    char *at = info->si_addr;
    if (at >= guard_low && at < guard_high) geng_stack_exhausted();
    signal(sig, SIG_DFL);
}

typedef struct {
    int (*entry)(int argc, char **argv);
    int argc;
    char **argv;
    int status;
    sigset_t mask;
} geng_program;

static void *program_thread(void *arg) {
    geng_program *p = arg;
    /* The mask the process started with, which `geng_sys_program`'s thread
     * gave up so that a signal is the program's thread's alone (D895). */
    pthread_sigmask(SIG_SETMASK, &p->mask, NULL);
    pthread_attr_t attr;
    void *low;
    size_t size;
    if (pthread_getattr_np(pthread_self(), &attr) == 0) {
        pthread_attr_getstack(&attr, &low, &size);
        pthread_attr_destroy(&attr);
        guard_low = (char *) low - GENG_GUARD;
        guard_high = (char *) low + 4096;
        geng_program_stack(low, (char *) low + size);
    } else {
        geng_crash("could not find the program thread's stack");
    }
    stack_t alt;
    alt.ss_sp = malloc(SIGSTKSZ * 4);
    alt.ss_size = SIGSTKSZ * 4;
    alt.ss_flags = 0;
    sigaltstack(&alt, NULL);
    struct sigaction on;
    memset(&on, 0, sizeof on);
    on.sa_sigaction = on_fault;
    on.sa_flags = SA_SIGINFO | SA_ONSTACK;
    sigemptyset(&on.sa_mask);
    sigaction(SIGSEGV, &on, NULL);
    sigaction(SIGBUS, &on, NULL);
    p->status = p->entry(p->argc, p->argv);
    fflush(stdout);
    fflush(stderr);
    return NULL;
}

int geng_sys_program(int (*entry)(int argc, char **argv), int argc, char **argv) {
    geng_program program = {.entry = entry, .argc = argc, .argv = argv};
    /* D895 (m4-puritty.md §VA5): this thread only waits for the program's,
     * so it blocks every signal a process is sent, and the kernel hands each
     * to the program's thread, which starts with the mask the process had
     * and decides alone. A signal the program reads from a signalfd is then
     * blocked everywhere, as signalfd needs. Left unblocked here: the faults,
     * which a thread raises in itself, and Boehm's signals for stopping this
     * thread during a collection. Blocked before the program's thread is
     * made, so that no signal finds this thread unblocked after the program
     * has blocked it. */
    sigset_t quiet;
    sigfillset(&quiet);
    int own[] = {SIGSEGV, SIGBUS, SIGFPE, SIGILL, SIGTRAP, SIGSYS, SIGABRT,
                 GC_get_suspend_signal(), GC_get_thr_restart_signal()};
    for (size_t n = 0; n < sizeof own / sizeof *own; n++) sigdelset(&quiet, own[n]);
    pthread_sigmask(SIG_BLOCK, &quiet, &program.mask);
    pthread_attr_t attr;
    pthread_attr_init(&attr);
    pthread_attr_setstacksize(&attr, GENG_STACK);
    pthread_attr_setguardsize(&attr, GENG_GUARD);
    pthread_t thread;
    if (GC_pthread_create(&thread, &attr, program_thread, &program) != 0) {
        fprintf(stderr, "could not start the program's thread\n");
        return 1;
    }
    GC_pthread_join(thread, NULL);
    return program.status;
}

#endif

/* ---- DESCRIPTORS (D527) ---------------------------------------------------- */

/* Item `k` of a `geng_array` of pointers, a write into one, and a header
 * with one pointer, as `geng_rt.c` has them. */
#define ITEMS(T, array) ((T *) GENG_ITEMS(array))
#define SET_ITEM(array, k, value)                                                                             \
    do {                                                                                                      \
        void **item_ = ITEMS(void *, array) + (k);                                                            \
        *item_ = (value);                                                                                     \
        geng_write_barrier((array), item_, *item_);                                                           \
    } while (0)

#define WORDS1(T, a) (GENG_HEADER_WORDS(T) | GENG_HEADER_POINTER(T, a))

static geng_array *pointers_alloc(int32_t length) { return geng_array_alloc(length, sizeof(void *), 0); }

/* A wait on a descriptor, as a timer is one on the clock: one-shot, answered
 * from the loop, and cancelled by marking it, since the loop drops a
 * cancelled one before it next polls. A quiet one is polled like the rest and
 * not counted by the stall rule (D774). */
struct geng_io {
    int fd;
    short events;
    void (*ready)(void *env, short revents);
    void *env;
    int cancelled;
    int quiet;
};

/* The waits, how many of them are not quiet as of the last prune, and
 * `io_poll`'s two arrays, each array's length its capacity. */
static geng_array *ios;
static int32_t io_count;
static int32_t io_loud;
static struct pollfd *polled;
static geng_array *readied;
static int32_t polled_capacity;
#define IO(k) (ITEMS(geng_io *, ios)[k])

geng_io *geng_io_wait(int fd, short events, void (*ready)(void *env, short revents), void *env) {
    geng_io *io = geng_alloc(sizeof *io, WORDS1(geng_io, env));
    io->fd = fd;
    io->events = events;
    io->ready = ready;
    io->env = env;
    io->cancelled = 0;
    io->quiet = 0;
    if (ios == NULL || io_count == ios->length) {
        geng_array *grown = pointers_alloc(ios ? ios->length * 2 : 16);
        if (io_count) memcpy(GENG_ITEMS(grown), GENG_ITEMS(ios), (size_t) io_count * sizeof(void *));
        ios = grown;
    }
    SET_ITEM(ios, io_count, io);
    io_count++;
    return io;
}

void geng_io_cancel(geng_io *io) {
    io->cancelled = 1;
    io->ready = NULL;
}

void geng_io_quiet(geng_io *io, int quiet) { io->quiet = quiet; }

static void io_prune(void) {
    int32_t kept = 0;
    io_loud = 0;
    for (int32_t k = 0; k < io_count; k++)
        if (!IO(k)->cancelled) {
            SET_ITEM(ios, kept, IO(k));
            kept++;
            if (!IO(k)->quiet) io_loud++;
        }
    for (int32_t k = kept; k < io_count; k++) IO(k) = NULL;
    io_count = kept;
}

/* Wait in poll(2) for at most `wait` ms, or without a limit when it is
 * negative, and hand on every descriptor that is ready, in the order they were
 * waited on. A wait registered by a `ready` is polled next time round; one
 * cancelled by an earlier `ready` in the same round is not handed on. */
static void io_poll(double wait) {
    if (io_count > polled_capacity) {
        polled = geng_alloc_atomic((size_t) io_count * sizeof *polled, GENG_HEADER_RAW((size_t) io_count * sizeof *polled));
        readied = pointers_alloc(io_count);
        polled_capacity = io_count;
    }
    int32_t n = io_count;
    for (int32_t k = 0; k < n; k++) polled[k] = (struct pollfd) {.fd = IO(k)->fd, .events = IO(k)->events};
    struct timespec t, *limit = NULL;
    if (wait >= 0) {
        long long ns = (long long) (wait * 1e6);
        t = (struct timespec) {(time_t) (ns / 1000000000LL), (long) (ns % 1000000000LL)};
        limit = &t;
    }
    if (ppoll(polled, (nfds_t) n, limit, NULL) <= 0) return;
    int32_t count = 0;
    for (int32_t k = 0; k < n; k++)
        if (polled[k].revents) {
            SET_ITEM(readied, count, IO(k));
            polled[count].revents = polled[k].revents;
            IO(k)->cancelled = 1;
            count++;
        }
    io_prune();
    for (int32_t k = 0; k < count; k++) {
        geng_io *io = ITEMS(geng_io *, readied)[k];
        ITEMS(geng_io *, readied)[k] = NULL;
        /* Marked above so that the loop drops it; a cancel since has taken
         * its `ready` away. */
        if (io->ready) {
            void (*ready)(void *, short) = io->ready;
            io->ready = NULL;
            ready(io->env, polled[k].revents);
        }
    }
}

int geng_sys_loop_prune(void) {
    io_prune();
    return io_loud > 0;
}

/* With no descriptor to wait on, a due timer is slept for; with neither,
 * the stall rule has already ended the loop. */
void geng_sys_loop_wait(double wait) {
    if (io_count > 0) {
        io_poll(wait);
    } else if (wait > 0) {
        struct timespec t = {(time_t) (wait / 1000.0), (long) (((long long) (wait * 1e6)) % 1000000000LL)};
        while (nanosleep(&t, &t) != 0 && errno == EINTR) {
        }
    }
}

/* ---- POSTS (D897) ---------------------------------------------------------- */

/* The wake is an eventfd the loop polls, made with the first post. */
static pthread_mutex_t post_lock = PTHREAD_MUTEX_INITIALIZER;
static int post_fd = -1;
static geng_io *post_io;

void geng_sys_post_lock(void) { pthread_mutex_lock(&post_lock); }
void geng_sys_post_unlock(void) { pthread_mutex_unlock(&post_lock); }

void geng_sys_post_wake(void) {
    uint64_t one = 1;
    while (write(post_fd, &one, sizeof one) < 0 && errno == EINTR) {
    }
}

/* The eventfd is readable. It is read before the queue is taken: a message
 * sent between the two is taken now, and one sent after finds the queue
 * empty and wakes the loop again. The other order could read away that
 * wake. */
static void posts_woken(void *env, short revents) {
    (void) env;
    (void) revents;
    post_io = NULL;
    uint64_t count;
    while (read(post_fd, &count, sizeof count) < 0 && errno == EINTR) {
    }
    geng_posts_ready();
}

int geng_sys_posts_open(void) {
    if (post_fd < 0) post_fd = eventfd(0, EFD_CLOEXEC | EFD_NONBLOCK);
    return post_fd >= 0;
}

void geng_sys_posts_arm(int any, int loud) {
    if (!any) {
        if (post_io) geng_io_cancel(post_io);
        post_io = NULL;
        return;
    }
    if (post_io == NULL) post_io = geng_io_wait(post_fd, POLLIN, posts_woken, NULL);
    geng_io_quiet(post_io, !loud);
}

void geng_sys_posts_quiet(int quiet) {
    if (post_io) geng_io_quiet(post_io, quiet);
}

/* ---- STANDARD OUTPUT AND ERROR (D1090) ------------------------------------- */

/* Every byte, as it is: a terminal on Linux reads UTF-8 itself. */
int geng_std_write(int which, const void *data, size_t length) {
    if (which != 1 && which != 2) return EINVAL;
    const char *d = data;
    while (length > 0) {
        ssize_t n = write(which, d, length);
        if (n < 0) {
            if (errno == EINTR) continue;
            return errno;
        }
        d += n;
        length -= (size_t) n;
    }
    return 0;
}

/* ---- THREADS --------------------------------------------------------------- */

/* The mask is the caller's for the moment `pthread_create` copies it, since
 * glibc 2.28, RHEL8's (D889), has no `pthread_attr_setsigmask_np`. A signal
 * sent in that moment waits, pending, until the caller's mask is back. */
int geng_thread_start(void *(*run)(void *arg), void *arg) {
    sigset_t all, before;
    sigfillset(&all);
    int faults[] = {SIGSEGV, SIGBUS, SIGFPE, SIGILL, SIGTRAP, SIGSYS, SIGABRT};
    for (size_t n = 0; n < sizeof faults / sizeof *faults; n++) sigdelset(&all, faults[n]);
    pthread_attr_t attr;
    pthread_attr_init(&attr);
    pthread_attr_setdetachstate(&attr, PTHREAD_CREATE_DETACHED);
    pthread_t thread;
    pthread_sigmask(SIG_BLOCK, &all, &before);
    int error = pthread_create(&thread, &attr, run, arg);
    pthread_sigmask(SIG_SETMASK, &before, NULL);
    pthread_attr_destroy(&attr);
    return error;
}
