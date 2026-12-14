/* `Os.File`'s rows (geng-lang docs/m3-os.md §OS19): D193's convention in C.
 * A regular file's call runs in place, on the scheduler's thread, and answers
 * at once (D527); a read or a write on a pipe to a child (§OS20) that would
 * block waits in the scheduler's `poll` instead, and the wait is what its
 * cancel stops. A read or a write interrupted by a signal is made again
 * (D530). A failure is the call's `errno` (`geng_os.h`); one about
 * the second of two paths has `GENG_OS_SECOND` added.
 *
 * `open` makes every descriptor non-blocking, which a regular file ignores, so
 * a FIFO or a device it opens waits in `poll` as a pipe does, and a FIFO
 * opened to write while nothing reads it is opened again on a timer until
 * something does, where open(2) would hold the scheduler (D775).
 *
 * A handle is a `geng_os_handle`, which `Os.File.Handle` wraps as an
 * `Extern.Handle`. Closing it sets its descriptor to -1, so a handle used
 * after `close` fails with `EBADF` and never reaches a descriptor that a later
 * `open` was given the same number as. */

#define _GNU_SOURCE

#include <fcntl.h>
#include <limits.h>
#include <poll.h>
#include <pthread.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/file.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <unistd.h>

#include "geng_os.h"

/* What `read` answers at most, and the buffer `copy` goes through. */
#define CHUNK 65536

static uint8_t chunk[CHUNK];

/* `Os.File.Kind`'s constructors, in order. */
enum { KIND_FILE, KIND_DIRECTORY, KIND_LINK, KIND_OTHER };

static int64_t kind_of(mode_t mode) {
    if (S_ISREG(mode)) return KIND_FILE;
    if (S_ISDIR(mode)) return KIND_DIRECTORY;
    if (S_ISLNK(mode)) return KIND_LINK;
    return KIND_OTHER;
}

static int64_t millis(struct timespec t) {
    return (int64_t) t.tv_sec * 1000 + (int64_t) (t.tv_nsec / 1000000);
}

/* What `Os.File.Metadata` is made from: the kind, the size, and the times of
 * the last change to the contents and the last read, in milliseconds since
 * the epoch. */
static geng_slot metadata(const struct stat *st) {
    geng_array *a = geng_array_alloc(4, sizeof(int64_t), 1);
    int64_t *items = geng_array_items(a);
    items[0] = kind_of(st->st_mode);
    items[1] = (int64_t) st->st_size;
    items[2] = millis(st->st_mtim);
    items[3] = millis(st->st_atim);
    return geng_slot_P(a);
}

static int write_all(int fd, const uint8_t *data, size_t left) {
    while (left > 0) {
        ssize_t n = write(fd, data, left);
        if (n >= 0) {
            data += n;
            left -= (size_t) n;
        } else if (errno != EINTR) {
            return -1;
        }
    }
    return 0;
}

static ssize_t read_some(int fd, void *into, size_t most) {
    ssize_t n;
    do n = read(fd, into, most);
    while (n < 0 && errno == EINTR);
    return n;
}

static int open_path(const char *path, int flags, mode_t mode) {
    int fd;
    do fd = open(path, flags | O_CLOEXEC, mode);
    while (fd < 0 && errno == EINTR);
    return fd;
}

/* A failure, after closing what the row had open. */
static geng_cancel fail_closing(geng_wait *wait, int code, int fd, int other) {
    if (fd >= 0) close(fd);
    if (other >= 0) close(other);
    return geng_os_fail(wait, code);
}

/* WHOLE FILES */

/* The whole file. The size `fstat` gives is where the buffer starts, one byte
 * over so that the end is seen without a second buffer; a file that grows, or
 * one that says it has no size as `/proc`'s do, grows the buffer. */
geng_cancel geng_os_file_readFile(void *path, geng_wait *wait) {
    GENG_OS_CPATH(p, path, wait);
    /* O_NONBLOCK, so that a FIFO with no writer does not hold the open */
    int fd = open_path(p, O_RDONLY | O_NONBLOCK, 0);
    if (fd < 0) return geng_os_fail(wait, errno);
    struct stat st;
    if (fstat(fd, &st) < 0) return fail_closing(wait, errno, fd, -1);
    if (S_ISFIFO(st.st_mode) || S_ISCHR(st.st_mode) || S_ISBLK(st.st_mode) || S_ISSOCK(st.st_mode))
        return fail_closing(wait, GENG_OS_STREAM, fd, -1);
    if (st.st_size > INT32_MAX) return fail_closing(wait, EFBIG, fd, -1);
    size_t capacity = st.st_size > 0 ? (size_t) st.st_size + 1 : 4096;
    geng_bytes *b = geng_os_bytes_alloc(capacity);
    size_t used = 0;
    for (;;) {
        if (used == capacity) {
            geng_bytes *bigger = geng_os_bytes_alloc(capacity * 2);
            memcpy(bigger->data, b->data, used);
            b = bigger;
            capacity *= 2;
        }
        ssize_t n = read_some(fd, b->data + used, capacity - used);
        if (n < 0) return fail_closing(wait, errno, fd, -1);
        if (n == 0) break;
        used += (size_t) n;
        /* one that grows as it is read, or says no size, stops here */
        if (used > INT32_MAX) return fail_closing(wait, EFBIG, fd, -1);
    }
    close(fd);
    b->length = (int32_t) used;
    return geng_os_succeed(wait, geng_slot_P(b));
}

/* `how` is 0 to replace what the file held, 1 to add to its end; either
 * makes the file when there is none. */
geng_cancel geng_os_file_writeFile(void *path, void *bytes, int32_t how, geng_wait *wait) {
    GENG_OS_CPATH(p, path, wait);
    geng_bytes *b = bytes;
    /* O_NONBLOCK, so that a FIFO with no reader fails the open (ENXIO) rather
     * than holding the program; a FIFO or a device is left to Os.File's
     * handle, which waits as a task (GENG_OS_STREAM, a security review's N5).
     * O_TRUNC empties only a regular file, which the flag does not change. */
    int fd = open_path(p, O_WRONLY | O_CREAT | O_NONBLOCK | (how == 1 ? O_APPEND : O_TRUNC), 0666);
    if (fd < 0) return geng_os_fail(wait, errno == ENXIO ? GENG_OS_STREAM : errno);
    struct stat st;
    if (fstat(fd, &st) < 0) return fail_closing(wait, errno, fd, -1);
    if (!S_ISREG(st.st_mode)) return fail_closing(wait, GENG_OS_STREAM, fd, -1);
    fcntl(fd, F_SETFL, fcntl(fd, F_GETFL) & ~O_NONBLOCK);
    if (write_all(fd, b->data, (size_t) b->length) < 0) return fail_closing(wait, errno, fd, -1);
    if (close(fd) < 0 && errno != EINTR) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* The contents of `from` into `to`, made or emptied, with `from`'s
 * permissions when it is made. `to` is opened without emptying it, so that
 * when it is `from` itself, by another spelling or a link, it is refused
 * whole (m3-os.md §OS46); a file is emptied after, and a FIFO or a device,
 * which cannot be, is written as it is. */
geng_cancel geng_os_file_copy(void *from, void *to, geng_wait *wait) {
    GENG_OS_CPATH(source, from, wait);
    char *target = geng_os_cpath(to);
    if (target == NULL) return geng_os_fail(wait, GENG_OS_NUL_IN_PATH + GENG_OS_SECOND);
    /* O_NONBLOCK on both, so that neither open waits for a FIFO's other
     * end: a FIFO or a device at either is left to Os.File, which copies
     * through handles that wait as tasks (GENG_OS_STREAM, a security
     * review's N5); the platform's own loop here would hold the program. */
    int in = open_path(source, O_RDONLY | O_NONBLOCK, 0);
    if (in < 0) return geng_os_fail(wait, errno);
    struct stat st;
    if (fstat(in, &st) < 0) return fail_closing(wait, errno, in, -1);
    if (S_ISDIR(st.st_mode)) return fail_closing(wait, EISDIR, in, -1);
    if (!S_ISREG(st.st_mode)) return fail_closing(wait, GENG_OS_STREAM, in, -1);
    int out = open_path(target, O_WRONLY | O_CREAT | O_NONBLOCK, st.st_mode & 0777);
    if (out < 0 && errno == ENXIO) return fail_closing(wait, GENG_OS_STREAM, in, -1);
    if (out < 0) return fail_closing(wait, errno + GENG_OS_SECOND, in, -1);
    struct stat ost;
    if (fstat(out, &ost) < 0) return fail_closing(wait, errno + GENG_OS_SECOND, in, out);
    if (ost.st_dev == st.st_dev && ost.st_ino == st.st_ino) return fail_closing(wait, GENG_OS_SAME_FILE + GENG_OS_SECOND, in, out);
    if (S_ISDIR(ost.st_mode)) return fail_closing(wait, EISDIR + GENG_OS_SECOND, in, out);
    if (!S_ISREG(ost.st_mode)) return fail_closing(wait, GENG_OS_STREAM, in, out);
    fcntl(in, F_SETFL, fcntl(in, F_GETFL) & ~O_NONBLOCK);
    fcntl(out, F_SETFL, fcntl(out, F_GETFL) & ~O_NONBLOCK);
    if (S_ISREG(ost.st_mode) && ftruncate(out, 0) < 0) return fail_closing(wait, errno + GENG_OS_SECOND, in, out);
    for (;;) {
        ssize_t n = read_some(in, chunk, CHUNK);
        if (n < 0) return fail_closing(wait, errno, in, out);
        if (n == 0) break;
        if (write_all(out, chunk, (size_t) n) < 0) return fail_closing(wait, errno + GENG_OS_SECOND, in, out);
    }
    close(in);
    if (close(out) < 0 && errno != EINTR) return geng_os_fail(wait, errno + GENG_OS_SECOND);
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* rename(2): a file or a directory, replacing a file at `to`. The platform
 * does not say which path a failure was about, and it is reported as the
 * first's, as node's is. */
geng_cancel geng_os_file_move(void *from, void *to, geng_wait *wait) {
    GENG_OS_CPATH(source, from, wait);
    char *target = geng_os_cpath(to);
    if (target == NULL) return geng_os_fail(wait, GENG_OS_NUL_IN_PATH + GENG_OS_SECOND);
    if (rename(source, target) < 0) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, geng_slot_U(0));
}

geng_cancel geng_os_file_remove(void *path, geng_wait *wait) {
    GENG_OS_CPATH(p, path, wait);
    if (unlink(p) < 0) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* `follow` is 1 to describe what a link leads to, 0 the link itself. */
geng_cancel geng_os_file_metadata(void *path, int32_t follow, geng_wait *wait) {
    GENG_OS_CPATH(p, path, wait);
    struct stat st;
    if ((follow ? stat(p, &st) : lstat(p, &st)) < 0) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, metadata(&st));
}

/* A time in milliseconds since the epoch, as `utimensat` takes it: the
 * seconds rounded down, so a time before 1970 keeps its milliseconds. */
static struct timespec timespec_of(int64_t ms) {
    int64_t s = ms / 1000, r = ms % 1000;
    if (r < 0) {
        r += 1000;
        s -= 1;
    }
    return (struct timespec) {.tv_sec = (time_t) s, .tv_nsec = (long) r * 1000000};
}

/* `which` is 1 to set the time of the last change, 2 the last read, 3 both;
 * the one not set is left as it is (m3-os.md §OS39). Following links. */
geng_cancel geng_os_file_setTimes(void *path, int64_t modified, int64_t accessed, int32_t which, geng_wait *wait) {
    GENG_OS_CPATH(p, path, wait);
    struct timespec ts[2];
    ts[0] = (which & 2) ? timespec_of(accessed) : (struct timespec) {.tv_nsec = UTIME_OMIT};
    ts[1] = (which & 1) ? timespec_of(modified) : (struct timespec) {.tv_nsec = UTIME_OMIT};
    if (utimensat(AT_FDCWD, p, ts, 0) < 0) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* 1 when something is there, following links; 0 when nothing is, which is
 * also when a directory on the way is a file. */
geng_cancel geng_os_file_exists(void *path, geng_wait *wait) {
    GENG_OS_CPATH(p, path, wait);
    struct stat st;
    if (stat(p, &st) == 0) return geng_os_succeed(wait, geng_slot_I4(1));
    if (errno == ENOENT || errno == ENOTDIR) return geng_os_succeed(wait, geng_slot_I4(0));
    return geng_os_fail(wait, errno);
}

geng_cancel geng_os_file_realPath(void *path, geng_wait *wait) {
    GENG_OS_CPATH(p, path, wait);
    char *real = realpath(p, NULL);
    if (real == NULL) return geng_os_fail(wait, errno);
    geng_bytes *b = geng_os_bytes(real, strlen(real));
    free(real);
    return geng_os_succeed(wait, geng_slot_P(b));
}

/* HANDLES */

/* `access` is `Os.File.Access`'s constructor: 0 to read, 1 to write, 2 both.
 * `creation` is `Os.File.Creation`'s, for writing: 0 the file must exist, 1
 * it is made if it does not, 2 it is made or emptied, 3 it must not exist. */

/* The handle of a descriptor `open` was given: a FIFO's is a pipe's. */
static geng_slot opened(int fd) {
    struct stat st;
    int fifo = fstat(fd, &st) == 0 && S_ISFIFO(st.st_mode);
    geng_os_handle *h = geng_os_handle_new(fd, fifo);
    h->fifo = fifo;
    return geng_slot_P(h);
}

/* Whether open(2)'s `ENXIO` was a FIFO with nothing reading it, which it
 * answers to a non-blocking open for writing; a socket's or a device's is a
 * failure. */
static int no_reader(const char *path) {
    struct stat st;
    return errno == ENXIO && stat(path, &st) == 0 && S_ISFIFO(st.st_mode);
}

/* An open for writing waiting for a FIFO's reader: tried again after `delay`
 * ms, which doubles from 1 to `OPEN_DELAY_MOST`. Nothing tells the program
 * that a reader has come: `poll` has no event for it, and inotify's `IN_OPEN`
 * comes only once a reader's own open has returned, which for a blocking one
 * is once a writer has come. A reader blocked in open(2) is counted as one,
 * so the next try succeeds. Its header names its pointers, and `timer`,
 * written after it is made, passes the write barrier (D565). */
typedef struct opening {
    char *path;
    geng_wait *wait;
    geng_timer *timer;
    int flags;
    int delay;
} opening;

#define OPEN_DELAY_MOST 64

#define OPENING_HEADER                                                                                        \
    (GENG_HEADER_WORDS(opening) | GENG_HEADER_POINTER(opening, path) | GENG_HEADER_POINTER(opening, wait) |    \
     GENG_HEADER_POINTER(opening, timer))

static void open_again(void *env);

static void open_later(opening *o) {
    o->timer = geng_timer_start(o->delay, open_again, o);
    geng_write_barrier(o, &o->timer, o->timer);
    if (o->delay < OPEN_DELAY_MOST) o->delay *= 2;
}

static void open_again(void *env) {
    opening *o = env;
    o->timer = NULL;
    int fd = open_path(o->path, o->flags, 0666);
    if (fd >= 0) geng_os_succeed(o->wait, opened(fd));
    else if (no_reader(o->path)) open_later(o);
    else geng_os_fail(o->wait, errno);
}

static geng_task *open_stop(void *env) {
    opening *o = env;
    if (o->timer != NULL) geng_timer_cancel(o->timer);
    o->timer = NULL;
    return NULL;
}

geng_cancel geng_os_file_open(void *path, int32_t access, int32_t creation, geng_wait *wait) {
    GENG_OS_CPATH(p, path, wait);
    int flags = (access == 0 ? O_RDONLY : access == 1 ? O_WRONLY : O_RDWR) | O_NONBLOCK;
    if (access != 0) {
        static const int by_creation[] = {0, O_CREAT, O_CREAT | O_TRUNC, O_CREAT | O_EXCL};
        flags |= by_creation[creation & 3];
    }
    int fd = open_path(p, flags, 0666);
    if (fd >= 0) return geng_os_succeed(wait, opened(fd));
    if (!no_reader(p)) return geng_os_fail(wait, errno);
    opening *o = geng_alloc(sizeof *o, OPENING_HEADER);
    *o = (opening) {.path = p, .wait = wait, .flags = flags, .delay = 1};
    open_later(o);
    return (geng_cancel) {open_stop, o};
}

/* A read or a write on a pipe that is waiting for the descriptor: what it
 * answers, how far a write has got, and the wait in `poll`, which the
 * process's cancel stops. While it waits it is on its handle's `parked`
 * list (`before`, `after`), so that `close` can fail it (m3-os.md §OS52).
 * Its header names its pointers, and each written after it is made passes
 * the write barrier (D565). */
typedef struct pending {
    geng_os_handle *handle;
    geng_bytes *bytes;
    size_t done;
    geng_wait *wait;
    geng_io *io;
    struct pending *before;
    struct pending *after;
    int64_t seq;
    int listed;
    int pad;
} pending;

#define PENDING_HEADER                                                                                        \
    (GENG_HEADER_WORDS(pending) | GENG_HEADER_POINTER(pending, handle) | GENG_HEADER_POINTER(pending, bytes) |   \
     GENG_HEADER_POINTER(pending, wait) | GENG_HEADER_POINTER(pending, io) | GENG_HEADER_POINTER(pending, before) | \
     GENG_HEADER_POINTER(pending, after))

static void park(pending *p) {
    if (p->listed) return;
    geng_os_handle *h = p->handle;
    pending *first = h->parked;
    p->before = NULL;
    p->after = first;
    geng_write_barrier(p, &p->after, first);
    if (first != NULL) {
        first->before = p;
        geng_write_barrier(first, &first->before, p);
    }
    h->parked = p;
    geng_write_barrier(h, &h->parked, p);
    p->listed = 1;
}

static void unpark(pending *p) {
    if (!p->listed) return;
    geng_os_handle *h = p->handle;
    if (p->before != NULL) {
        p->before->after = p->after;
        geng_write_barrier(p->before, &p->before->after, p->after);
    } else {
        h->parked = p->after;
        geng_write_barrier(h, &h->parked, p->after);
    }
    if (p->after != NULL) {
        p->after->before = p->before;
        geng_write_barrier(p->after, &p->after->before, p->before);
    }
    p->before = NULL;
    p->after = NULL;
    p->listed = 0;
}

static void pending_wait(pending *p, short events, void (*ready)(void *env, short revents)) {
    park(p);
    p->io = geng_io_wait(p->handle->fd, events, ready, p);
    geng_write_barrier(p, &p->io, p->io);
}

static geng_task *pending_stop(void *env) {
    pending *p = env;
    if (p->io != NULL) geng_io_cancel(p->io);
    p->io = NULL;
    unpark(p);
    return NULL;
}

/* Bytes a read took and gave back (D1045): kept on the handle in the order
 * the reads took them, unless the handle has been closed since. */
static void keep(geng_os_handle *h, int64_t seq, void *bytes) {
    if (h->fd < 0) return;
    geng_os_kept *k = geng_alloc(sizeof *k, GENG_OS_KEPT_HEADER);
    *k = (geng_os_kept) {.next = NULL, .bytes = bytes, .seq = seq};
    geng_os_kept *before = NULL, *after = h->kept;
    while (after != NULL && after->seq < seq) {
        before = after;
        after = after->next;
    }
    k->next = after;
    if (before == NULL) {
        h->kept = k;
        geng_write_barrier(h, &h->kept, k);
    } else {
        before->next = k;
        geng_write_barrier(before, &before->next, k);
    }
}

/* A read that lost a race with its answer unread: its bytes go back. */
static void read_given_back(void *env, geng_slot bytes) {
    pending *p = env;
    keep(p->handle, p->seq, geng_get_P(bytes));
}

static void answer_read(pending *p, void *bytes) {
    geng_succeed_giving_back(p->wait, geng_slot_P(bytes), read_given_back, p);
}

/* What a regular file's reads kept is ahead of where the program has read,
 * and the descriptor's offset is past it: before a seek, a write or a new
 * length, the offset goes back over it and it is dropped. A pipe's stays
 * for the next read. */
static void unkeep(geng_os_handle *h) {
    if (h->kept == NULL || h->pipe || h->standard || h->fifo) return;
    off_t length = 0;
    for (geng_os_kept *k = h->kept; k != NULL; k = k->next) length += (off_t) ((geng_bytes *) k->bytes)->length;
    if (h->fd >= 0) lseek(h->fd, -length, SEEK_CUR);
    h->kept = NULL;
}

/* The next piece, answered, or 0 when the pipe has nothing yet. */
static int try_read(pending *p) {
    ssize_t n = read_some(p->handle->fd, chunk, CHUNK);
    if (n < 0 && errno == EAGAIN) return 0;
    if (n < 0 && errno == EIO && p->handle->terminal) n = 0;
    if (n < 0) {
        geng_os_fail(p->wait, errno);
        return 1;
    }
    p->seq = p->handle->taken++;
    answer_read(p, geng_os_bytes(chunk, (size_t) n));
    return 1;
}

static void read_ready(void *env, short revents) {
    (void) revents;
    pending *p = env;
    p->io = NULL;
    if (try_read(p)) unpark(p);
    else pending_wait(p, POLLIN, read_ready);
}

/* The next piece, at most `CHUNK` bytes, and none at the end. A standard
 * handle's descriptor may block, and a FIFO's answers the end before a
 * writer has come, so their read waits to be told there is something first,
 * and the rest of the program runs meanwhile. */
geng_cancel geng_os_file_read(void *handle, geng_wait *wait) {
    /* a closed handle fails now: a standard or FIFO handle would wait on
     * descriptor -1, which poll never reports (a security review's N6) */
    if (((geng_os_handle *) handle)->fd < 0) return geng_os_fail(wait, EBADF);
    pending *p = geng_alloc(sizeof *p, PENDING_HEADER);
    *p = (pending) {.handle = handle, .wait = wait};
    geng_os_kept *k = p->handle->kept;
    if (k != NULL && p->handle->fd >= 0) {
        p->handle->kept = k->next;
        geng_write_barrier(p->handle, &p->handle->kept, k->next);
        p->seq = k->seq;
        answer_read(p, k->bytes);
        return (geng_cancel) {0};
    }
    if (!p->handle->standard && !p->handle->fifo && try_read(p)) return (geng_cancel) {0};
    pending_wait(p, POLLIN, read_ready);
    return (geng_cancel) {pending_stop, p};
}

/* write(2) on a pipe with `SIGPIPE` blocked, so that a pipe whose reader has
 * gone fails with `EPIPE` and does not end the program; the signal the write
 * raised is taken, unless one was waiting already. */
static ssize_t write_pipe(int fd, const uint8_t *data, size_t n) {
    sigset_t pipe_only, before, waiting;
    sigemptyset(&pipe_only);
    sigaddset(&pipe_only, SIGPIPE);
    sigpending(&waiting);
    int was_waiting = sigismember(&waiting, SIGPIPE);
    pthread_sigmask(SIG_BLOCK, &pipe_only, &before);
    ssize_t written = write(fd, data, n);
    if (written < 0 && errno == EPIPE && !was_waiting) {
        struct timespec none = {0, 0};
        while (sigtimedwait(&pipe_only, NULL, &none) < 0 && errno == EINTR) {}
        errno = EPIPE;
    }
    int saved = errno;
    pthread_sigmask(SIG_SETMASK, &before, NULL);
    errno = saved;
    return written;
}

/* A write on the handle's descriptor: a socket's with `MSG_NOSIGNAL`, one
 * call; a pty's master plain, since it fails `EIO` and never raises
 * `SIGPIPE`; another pipe's with `SIGPIPE` masked around it; a file's
 * plain (m3-os.md §OS53, where every pipe's took four calls). */
static ssize_t write_handle(geng_os_handle *h, const uint8_t *data, size_t n) {
    if (h->pipe == GENG_OS_SOCKET) return send(h->fd, data, n, MSG_NOSIGNAL);
    if (h->pipe && !h->terminal) return write_pipe(h->fd, data, n);
    return write(h->fd, data, n);
}

/* Every byte left, answered, or 0 when the pipe is full. */
static int try_write(pending *p) {
    size_t length = (size_t) p->bytes->length;
    while (p->done < length) {
        ssize_t n = write_handle(p->handle, p->bytes->data + p->done, length - p->done);
        if (n >= 0) p->done += (size_t) n;
        else if (errno == EAGAIN) return 0;
        else if (errno != EINTR) {
            geng_os_fail(p->wait, errno);
            return 1;
        }
    }
    geng_os_succeed(p->wait, geng_slot_U(0));
    return 1;
}

static void write_ready(void *env, short revents) {
    (void) revents;
    pending *p = env;
    p->io = NULL;
    if (try_write(p)) unpark(p);
    else pending_wait(p, POLLOUT, write_ready);
}

geng_cancel geng_os_file_write(void *handle, void *bytes, geng_wait *wait) {
    unkeep(handle);
    pending *p = geng_alloc(sizeof *p, PENDING_HEADER);
    *p = (pending) {.handle = handle, .bytes = bytes, .wait = wait};
    if (try_write(p)) return (geng_cancel) {0};
    pending_wait(p, POLLOUT, write_ready);
    return (geng_cancel) {pending_stop, p};
}

/* D1049 (`m3-os.md` §OS30): what the handle takes now, and the count, 0 when
 * it takes none. It never waits, so a race has nothing of it to lose. */
geng_cancel geng_os_file_writeSome(void *handle, void *bytes, geng_wait *wait) {
    geng_os_handle *h = handle;
    geng_bytes *b = bytes;
    unkeep(h);
    size_t length = (size_t) b->length, done = 0;
    while (done < length) {
        ssize_t n = write_handle(h, b->data + done, length - done);
        if (n >= 0) done += (size_t) n;
        else if (errno == EAGAIN) break;
        else if (errno != EINTR) {
            if (done > 0) break;
            return geng_os_fail(wait, errno);
        }
    }
    return geng_os_succeed(wait, geng_slot_I4((int32_t) done));
}

static void writable_ready(void *env, short revents) {
    (void) revents;
    pending *p = env;
    p->io = NULL;
    unpark(p);
    geng_os_succeed(p->wait, geng_slot_U(0));
}

/* D1049: answers once the handle takes bytes, at once if it does now, or
 * once it has failed, which the next write says. It takes nothing, so a
 * race may cancel it freely. */
geng_cancel geng_os_file_writable(void *handle, geng_wait *wait) {
    geng_os_handle *h = handle;
    if (h->fd < 0) return geng_os_fail(wait, EBADF);
    struct pollfd p = {h->fd, POLLOUT, 0};
    int r;
    do r = poll(&p, 1, 0);
    while (r < 0 && errno == EINTR);
    if (r < 0) return geng_os_fail(wait, errno);
    if (r > 0) return geng_os_succeed(wait, geng_slot_U(0));
    pending *w = geng_alloc(sizeof *w, PENDING_HEADER);
    *w = (pending) {.handle = h, .wait = wait};
    pending_wait(w, POLLOUT, writable_ready);
    return (geng_cancel) {pending_stop, w};
}

/* `whence` is `Os.File.Position`'s constructor: from the start, from where
 * the handle is, from the end. Answers where the handle is now. */
geng_cancel geng_os_file_seek(void *handle, int32_t whence, int64_t offset, geng_wait *wait) {
    geng_os_handle *h = handle;
    unkeep(h);
    off_t at = lseek(h->fd, (off_t) offset, whence == 0 ? SEEK_SET : whence == 1 ? SEEK_CUR : SEEK_END);
    if (at < 0) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, geng_slot_I8((int64_t) at));
}

geng_cancel geng_os_file_setLength(void *handle, int64_t length, geng_wait *wait) {
    geng_os_handle *h = handle;
    unkeep(h);
    int r;
    do r = ftruncate(h->fd, (off_t) length);
    while (r < 0 && errno == EINTR);
    if (r < 0) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* An exclusive lock on the whole file, taken without waiting (m3-os.md
 * §OS35): 1 when taken, 0 when another open file description holds one.
 * flock's lock goes with the descriptor, so closing the handle, or the
 * process ending however it ends, lets it go. */
geng_cancel geng_os_file_tryLock(void *handle, geng_wait *wait) {
    geng_os_handle *h = handle;
    int r;
    do r = flock(h->fd, LOCK_EX | LOCK_NB);
    while (r < 0 && errno == EINTR);
    if (r == 0) return geng_os_succeed(wait, geng_slot_I4(1));
    if (errno == EWOULDBLOCK) return geng_os_succeed(wait, geng_slot_I4(0));
    return geng_os_fail(wait, errno);
}

geng_cancel geng_os_file_handleMetadata(void *handle, geng_wait *wait) {
    geng_os_handle *h = handle;
    struct stat st;
    if (fstat(h->fd, &st) < 0) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, metadata(&st));
}

/* Who owns what a handle has open (m3-os.md §OS40): 0 this process's
 * effective user, 1 root, 3 another; Linux has no Administrators (2). */
geng_cancel geng_os_file_owner(void *handle, geng_wait *wait) {
    geng_os_handle *h = handle;
    struct stat st;
    if (fstat(h->fd, &st) < 0) return geng_os_fail(wait, errno);
    int32_t who = st.st_uid == geteuid() ? 0 : st.st_uid == 0 ? 1 : 3;
    return geng_os_succeed(wait, geng_slot_I4(who));
}

/* The program's standard input (0), output (1) or error (2), as a handle
 * (D546). Each call answers a new handle on the same descriptor. */
geng_cancel geng_os_file_standard(int32_t which, geng_wait *wait) {
    geng_os_handle *h = geng_os_handle_new(which, 0);
    h->standard = 1;
    return geng_os_succeed(wait, geng_slot_P(h));
}

/* The descriptor is given up whatever close(2) says, as Linux gives it up: a
 * close that failed is not made again (close(2), "Dealing with error
 * returns"). What it said is the answer, except `EINTR`, which says nothing
 * about the file. The reads and writes parked on it fail first with
 * `EBADF`, as Windows' are cancelled: their wait holds the descriptor's
 * number, which the next `open`, pipe or pty may be given, and would have
 * watched that file instead (m3-os.md §OS52). */
geng_cancel geng_os_file_close(void *handle, geng_wait *wait) {
    geng_os_handle *h = handle;
    int fd = h->fd;
    if (fd < 0) return geng_os_fail(wait, EBADF);
    h->fd = -1;
    h->kept = NULL;
    for (pending *p = h->parked, *next; p != NULL; p = next) {
        next = p->after;
        p->before = NULL;
        p->after = NULL;
        p->listed = 0;
        if (p->io != NULL) geng_io_cancel(p->io);
        p->io = NULL;
        geng_os_fail(p->wait, EBADF);
    }
    h->parked = NULL;
    if (h->standard) return geng_os_succeed(wait, geng_slot_U(0));
    if (close(fd) < 0 && errno != EINTR) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, geng_slot_U(0));
}
