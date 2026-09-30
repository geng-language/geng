/* `Os.File`'s rows (geng-lang docs/m3-os.md §OS19): D193's convention in C,
 * each answering at once. A regular file's call runs in place, on the
 * scheduler's thread (D527), and a read or a write interrupted by a signal is
 * made again (D530). A failure is the call's `errno` (`geng_os.h`); one about
 * the second of two paths has `GENG_OS_SECOND` added.
 *
 * A handle is a `geng_os_handle`, which `Os.File.Handle` wraps as an
 * `Extern.Handle`. Closing it sets its descriptor to -1, so a handle used
 * after `close` fails with `EBADF` and never reaches a descriptor that a later
 * `open` was given the same number as. */

#define _GNU_SOURCE

#include <fcntl.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <unistd.h>

#include "geng_os.h"

/* What `read` answers at most, and the buffer `copy` goes through. */
#define CHUNK 65536

static uint8_t chunk[CHUNK];

typedef struct geng_os_handle {
    int fd;
} geng_os_handle;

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
    int fd = open_path(p, O_RDONLY, 0);
    if (fd < 0) return geng_os_fail(wait, errno);
    struct stat st;
    if (fstat(fd, &st) < 0) return fail_closing(wait, errno, fd, -1);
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
    }
    close(fd);
    if (used > INT32_MAX) return geng_os_fail(wait, EFBIG);
    b->length = (int32_t) used;
    return geng_os_succeed(wait, geng_slot_P(b));
}

/* `how` is 0 to replace what the file held, 1 to add to its end; either
 * makes the file when there is none. */
geng_cancel geng_os_file_writeFile(void *path, void *bytes, int32_t how, geng_wait *wait) {
    GENG_OS_CPATH(p, path, wait);
    geng_bytes *b = bytes;
    int fd = open_path(p, O_WRONLY | O_CREAT | (how == 1 ? O_APPEND : O_TRUNC), 0666);
    if (fd < 0) return geng_os_fail(wait, errno);
    if (write_all(fd, b->data, (size_t) b->length) < 0) return fail_closing(wait, errno, fd, -1);
    if (close(fd) < 0 && errno != EINTR) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* The contents of `from` into `to`, made or emptied, with `from`'s
 * permissions when it is made. */
geng_cancel geng_os_file_copy(void *from, void *to, geng_wait *wait) {
    GENG_OS_CPATH(source, from, wait);
    char *target = geng_os_cpath(to);
    if (target == NULL) return geng_os_fail(wait, GENG_OS_NUL_IN_PATH + GENG_OS_SECOND);
    int in = open_path(source, O_RDONLY, 0);
    if (in < 0) return geng_os_fail(wait, errno);
    struct stat st;
    if (fstat(in, &st) < 0) return fail_closing(wait, errno, in, -1);
    if (S_ISDIR(st.st_mode)) return fail_closing(wait, EISDIR, in, -1);
    int out = open_path(target, O_WRONLY | O_CREAT | O_TRUNC, st.st_mode & 0777);
    if (out < 0) return fail_closing(wait, errno + GENG_OS_SECOND, in, -1);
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
geng_cancel geng_os_file_open(void *path, int32_t access, int32_t creation, geng_wait *wait) {
    GENG_OS_CPATH(p, path, wait);
    int flags = access == 0 ? O_RDONLY : access == 1 ? O_WRONLY : O_RDWR;
    if (access != 0) {
        static const int by_creation[] = {0, O_CREAT, O_CREAT | O_TRUNC, O_CREAT | O_EXCL};
        flags |= by_creation[creation & 3];
    }
    int fd = open_path(p, flags, 0666);
    if (fd < 0) return geng_os_fail(wait, errno);
    geng_os_handle *h = geng_alloc_atomic(sizeof *h);
    h->fd = fd;
    return geng_os_succeed(wait, geng_slot_P(h));
}

/* The next piece, at most `CHUNK` bytes, and none at the end. */
geng_cancel geng_os_file_read(void *handle, geng_wait *wait) {
    geng_os_handle *h = handle;
    ssize_t n = read_some(h->fd, chunk, CHUNK);
    if (n < 0) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, geng_slot_P(geng_os_bytes(chunk, (size_t) n)));
}

geng_cancel geng_os_file_write(void *handle, void *bytes, geng_wait *wait) {
    geng_os_handle *h = handle;
    geng_bytes *b = bytes;
    if (write_all(h->fd, b->data, (size_t) b->length) < 0) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* `whence` is `Os.File.Position`'s constructor: from the start, from where
 * the handle is, from the end. Answers where the handle is now. */
geng_cancel geng_os_file_seek(void *handle, int32_t whence, int64_t offset, geng_wait *wait) {
    geng_os_handle *h = handle;
    off_t at = lseek(h->fd, (off_t) offset, whence == 0 ? SEEK_SET : whence == 1 ? SEEK_CUR : SEEK_END);
    if (at < 0) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, geng_slot_I8((int64_t) at));
}

geng_cancel geng_os_file_setLength(void *handle, int64_t length, geng_wait *wait) {
    geng_os_handle *h = handle;
    int r;
    do r = ftruncate(h->fd, (off_t) length);
    while (r < 0 && errno == EINTR);
    if (r < 0) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, geng_slot_U(0));
}

geng_cancel geng_os_file_handleMetadata(void *handle, geng_wait *wait) {
    geng_os_handle *h = handle;
    struct stat st;
    if (fstat(h->fd, &st) < 0) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, metadata(&st));
}

/* The descriptor is given up whatever close(2) says, as Linux gives it up: a
 * close that failed is not made again (close(2), "Dealing with error
 * returns"). What it said is the answer, except `EINTR`, which says nothing
 * about the file. */
geng_cancel geng_os_file_close(void *handle, geng_wait *wait) {
    geng_os_handle *h = handle;
    int fd = h->fd;
    if (fd < 0) return geng_os_fail(wait, EBADF);
    h->fd = -1;
    if (close(fd) < 0 && errno != EINTR) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, geng_slot_U(0));
}
