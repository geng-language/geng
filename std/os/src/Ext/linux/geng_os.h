/* What `os`'s rows share (geng-lang docs/m3-os.md §OS19, §OS20): making a
 * `Bytes`, making a C string of a path's bytes, a handle, and failing with
 * `errno`.
 *
 * A row the platform refuses fails with the code, an `Int`, and nothing else,
 * and `Os.Internal.Row` makes the `Os.Error.Error` of it through
 * `geng_os_error_kind` and `geng_os_error_detail`. A code of their own for
 * what the platform has no code for is negative, and one about the second of
 * a call's two paths has `GENG_OS_SECOND` added. */

#ifndef GENG_OS_H
#define GENG_OS_H

#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>

#include "geng.h"

/* A path whose bytes hold a NUL, which no C call can be handed: the kind is
 * `InvalidPath`. */
#define GENG_OS_NUL_IN_PATH (-1)

/* `readFile`'s answer for a path that is not a file on a disk, a FIFO, a
 * device or a socket, read nothing of: `Os.File.readFile` reads it through a
 * handle instead, which waits without holding the scheduler and stops at
 * 2^31 - 1 bytes (m3-os.md §OS44); `writeFile`'s and `copy`'s, which write
 * through a handle the same way (§OS56). -6, a number of its own: it was -2,
 * Windows' GENG_OS_NOT_WTF8, so a path that is not WTF-8 was taken for one. */
#define GENG_OS_STREAM (-6)

/* `copy`'s two paths naming one file, by two spellings or a link: copying
 * it onto itself would empty it, so it is refused, about the second path.
 * The kind is `Other` (m3-os.md §OS46). */
#define GENG_OS_SAME_FILE (-3)

/* `makeTemporary`'s prefix holding a separator, which would make the
 * directory somewhere other than the temporary directory, or fail about a
 * path the caller did not write (m3-os.md §OS53): the kind is
 * `InvalidPath`. */
#define GENG_OS_SEPARATOR (-5)

/* A handle's `pipe` for a connection's socket: a pipe still (read as it
 * comes, its bytes kept for the next read), and written with `send`'s
 * `MSG_NOSIGNAL` in one call, where a pipe's write masks `SIGPIPE` around
 * it (m3-os.md §OS53). */
#define GENG_OS_SOCKET 2

/* Whether a path `readlink` read from /proc names a file removed since,
 * which the kernel says by " (deleted)" after it: the suffix is there and
 * nothing is at the path it ends (m3-os.md §OS53). */
static inline int geng_os_deleted(const char *path, size_t n) {
    static const char suffix[] = " (deleted)";
    size_t k = sizeof suffix - 1;
    if (n < k || memcmp(path + n - k, suffix, k) != 0) return 0;
    char *whole = malloc(n + 1);
    if (whole == NULL) return 0;
    memcpy(whole, path, n);
    whole[n] = 0;
    struct stat st;
    int there = stat(whole, &st) == 0;
    free(whole);
    return !there;
}

/* A name lookup's failure (Dnene41): getaddrinfo(3)'s code, which is
 * negative, added to this. `EAI_SYSTEM`'s is `errno`'s code instead. */
#define GENG_OS_GAI (-1000)

/* Added to a code about the second of a call's two paths. */
#define GENG_OS_SECOND (1 << 20)

/* `n` bytes, uninitialized, in a block Boehm does not scan: the struct's own
 * `data` points into the block, 32 bytes in, which keeps nothing else. */
static inline geng_bytes *geng_os_bytes_alloc(size_t n) {
    geng_bytes *b = geng_alloc_atomic(sizeof *b + n, GENG_HEADER_BYTES(sizeof *b + n));
    b->length = (int32_t) n;
    b->pad = 0;
    b->data = (uint8_t *) (b + 1);
    b->buffer = NULL;
    b->block = NULL;
    return b;
}

static inline geng_bytes *geng_os_bytes(const void *s, size_t n) {
    geng_bytes *b = geng_os_bytes_alloc(n);
    if (n > 0) memcpy(b->data, s, n);
    return b;
}

/* A path's bytes as a C string, or NULL when they hold a NUL. */
static inline char *geng_os_cpath(void *path) {
    geng_bytes *p = path;
    size_t n = (size_t) p->length;
    if (n > 0 && memchr(p->data, 0, n) != NULL) return NULL;
    char *s = geng_alloc_atomic(n + 1, GENG_HEADER_RAW(n + 1));
    if (n > 0) memcpy(s, p->data, n);
    s[n] = 0;
    return s;
}

/* An open file or pipe, which `Os.File.Handle` wraps as an `Extern.Handle`.
 * `fd` is -1 once it is closed. `pipe` is 1 for a pipe to a child
 * (`Os.Process`, §OS20), whose descriptor is non-blocking: a read or a write
 * that would block waits in the scheduler's `poll` (D527), and a write to a
 * pipe nobody reads fails with `EPIPE` instead of ending the program.
 * `standard` is 1 for the program's own standard input, output or error
 * (D546), whose descriptor is the parent's to set up and is left as it is:
 * a read waits for `POLLIN` before it reads, and closing one gives up the
 * handle without closing the descriptor. `fifo` is 1 for a FIFO `Os.File.open`
 * found in the file system (D775), which is a pipe as well: its descriptor is
 * non-blocking, and read(2) on it answers the end before any writer has come,
 * so a read waits for `POLLIN` or `POLLHUP` first, as a standard handle's
 * does. `terminal` is 1 for the master of a pty a child was started on
 * (`m3-os.md` §OS25), a pipe too, whose read answers `EIO` once every slave
 * is closed: the end, which the read answers as a pipe's 0.
 * A connection (`Os.Net`, `geng_os_net.c`) is a pipe as well: its socket is
 * non-blocking, read and written as a child's pipe is.
 *
 * `kept` holds what a read took from the descriptor and then gave back
 * because it lost a race before its answer was read (D1045, `m3-os.md`
 * §OS27), in the order the reads took it, and the next read answers it
 * before reading again. `taken` numbers the reads that took something, so
 * that bytes given back by more than one loser go back in that order.
 * `parked` lists the reads and writes waiting in `poll` on the descriptor,
 * which `close` fails, since their wait holds its number and not the
 * handle (m3-os.md §OS52). */
typedef struct geng_os_kept {
    struct geng_os_kept *next;
    void *bytes;
    int64_t seq;
} geng_os_kept;

#define GENG_OS_KEPT_HEADER                                                                     \
    (GENG_HEADER_WORDS(geng_os_kept) | GENG_HEADER_POINTER(geng_os_kept, next) |                 \
     GENG_HEADER_POINTER(geng_os_kept, bytes))

typedef struct geng_os_handle {
    geng_os_kept *kept;
    void *parked;
    int64_t taken;
    int fd;
    int pipe;
    int standard;
    int fifo;
    int terminal;
    int pad;
} geng_os_handle;

#define GENG_OS_HANDLE_HEADER                                                                   \
    (GENG_HEADER_WORDS(geng_os_handle) | GENG_HEADER_POINTER(geng_os_handle, kept) |              \
     GENG_HEADER_POINTER(geng_os_handle, parked))

static inline geng_os_handle *geng_os_handle_new(int fd, int pipe) {
    geng_os_handle *h = geng_alloc(sizeof *h, GENG_OS_HANDLE_HEADER);
    h->kept = NULL;
    h->parked = NULL;
    h->taken = 0;
    h->fd = fd;
    h->pipe = pipe;
    h->standard = 0;
    h->fifo = 0;
    h->terminal = 0;
    h->pad = 0;
    return h;
}

static inline geng_cancel geng_os_fail(geng_wait *wait, int code) {
    geng_fail(wait, geng_slot_I4(code));
    return (geng_cancel) {0};
}

static inline geng_cancel geng_os_succeed(geng_wait *wait, geng_slot value) {
    geng_succeed(wait, value);
    return (geng_cancel) {0};
}

/* The C string of `path`, or the row fails with `GENG_OS_NUL_IN_PATH`. */
#define GENG_OS_CPATH(name, path, wait)                                     \
    char *name = geng_os_cpath(path);                                       \
    if (name == NULL) return geng_os_fail(wait, GENG_OS_NUL_IN_PATH)

/* Between `Os.Signal` and `Os.Terminal` (geng-lang m4-terminal.md §TU13,
 * Dgmk116). The terminal's size as `standardOutputTerminal` packs it, columns
 * times 65536 and rows, for a resize listener's message; and a signal's
 * disposition for when nobody listens for it, put in place now if nobody
 * does, or kept for when the last listener stops if one does. */
struct sigaction;
int32_t geng_os_terminal_packed_size(void);
void geng_os_signal_fallback(int signo, const struct sigaction *now, struct sigaction *was);

#endif
