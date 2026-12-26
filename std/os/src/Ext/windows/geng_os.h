/* What `os`'s rows share on Windows (geng-lang docs/m4-windows.md §WN16):
 * making a `Bytes`, a path's bytes as UTF-16, a handle, and failing with
 * `GetLastError`'s code.
 *
 * A row the platform refuses fails with the code, an `Int`, and nothing else,
 * as on Linux, and `Os.Internal.Row` makes the `Os.Error.Error` of it through
 * `geng_os_error_kind` and `geng_os_error_detail`, which on Windows read a
 * Win32 error code. A code of their own for what the platform has no code for
 * is negative, and one about the second of a call's two paths has
 * `GENG_OS_SECOND` added.
 *
 * Text crosses as WTF-8 (D1076): a name that is valid UTF-16 is its UTF-8, and
 * a lone surrogate, which Windows allows in a name, is the three bytes UTF-8
 * would give it, so every name the system answers is one it takes back. */

#ifndef GENG_OS_H
#define GENG_OS_H

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <winsock2.h>

#include <string.h>

#include "geng.h"

/* A path whose bytes hold a NUL, which no call can be handed: the kind is
 * `InvalidPath`. */
#define GENG_OS_NUL_IN_PATH (-1)

/* `readFile`'s answer for a path that is not a file on a disk, a FIFO, a
 * device or a socket, read nothing of: `Os.File.readFile` reads it through a
 * handle instead, which waits without holding the scheduler and stops at
 * 2^31 - 1 bytes (m3-os.md §OS44); `writeFile`'s and `copy`'s, which write
 * through a handle the same way (§OS56). -6, a number of its own: it was -2,
 * Windows' GENG_OS_NOT_WTF8, so a path that is not WTF-8 was taken for one. */
#define GENG_OS_STREAM (-6)

/* A path whose bytes are not WTF-8, which names nothing on Windows: the kind
 * is `InvalidPath`. */
#define GENG_OS_NOT_WTF8 (-2)

/* `copy`'s two paths naming one file, by two spellings or a link: copying
 * it onto itself would empty it, so it is refused, about the second path.
 * The kind is `Other` (m3-os.md §OS46). */
#define GENG_OS_SAME_FILE (-3)

/* The system's random generator failing (`rand_s`, which answers a C
 * `errno` and not a Windows code): `Os.Random.bytes` and `makeTemporary`
 * fail with this rather than wait or guess (m3-os.md §OS47). The kind is
 * `Other`. */
#define GENG_OS_NO_RANDOM (-4)

/* `makeTemporary`'s prefix holding a separator, which would make the
 * directory somewhere other than the temporary directory, or fail about a
 * path the caller did not write (m3-os.md §OS53): the kind is
 * `InvalidPath`. */
#define GENG_OS_SEPARATOR (-5)

/* A signal Windows has no event for (D1077): `GENG_OS_NO_SIGNAL - n` for
 * POSIX's signal `n`, so the detail can name it. The kind is `Other`. */
#define GENG_OS_NO_SIGNAL (-100)

/* Added to a code about the second of a call's two paths. */
#define GENG_OS_SECOND (1 << 20)

/* `n` bytes, uninitialized, in a block Boehm does not scan. */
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

/* UTF-16 to WTF-8: `count` units, or up to the first NUL when `count` is -1. */
geng_bytes *geng_os_wtf8(const wchar_t *units, ptrdiff_t count);

/* WTF-8 to UTF-16, NUL-terminated, in a block Boehm does not scan, or NULL
 * with `*code` set: `GENG_OS_NUL_IN_PATH` for a NUL, `GENG_OS_NOT_WTF8` for
 * bytes that are not WTF-8. */
wchar_t *geng_os_wide(geng_bytes *bytes, int *code);

/* An open file or pipe, which `Os.File.Handle` wraps as an `Extern.Handle`.
 * `handle` is NULL once it is closed. `pipe` is 1 for an overlapped pipe
 * associated with the loop's completion port (a child's), whose reads and
 * writes are started and answered when they complete. `standard` is 1 for the
 * program's own standard input, output or error, which the parent set up and
 * which may be a console, a pipe that cannot be overlapped, or a file: a read
 * runs on a thread of its own, and closing one gives up the handle without
 * closing what it names. `terminal` is 1 for a pseudo console's pipes
 * (§WN18): `handle` is the one its output is read from and `input` the one
 * what is typed is written to, both overlapped, and `console` is the pseudo
 * console, NULL once it is closed. `socket` is 1 for a connection
 * (`Os.Net`, `geng_os_net.c`), a pipe too, whose `handle` is a SOCKET that
 * only closesocket may close.
 *
 * `kept` holds what a read took and then gave back because it lost a race
 * before its answer was read (D1045, `m3-os.md` §OS27), in the order the
 * reads took it, and the next read answers it before reading again; a read
 * still in flight when it lost is `reading`, and what it takes is kept when it
 * completes. `taken` numbers the reads that took something.
 *
 * `writing` counts the writes in flight on a pipe, `waiters` are the
 * `writable`s waiting for none to be, and `failed` is the error a write
 * nobody waited for ended with, which the next write answers (D1049,
 * restated for completions in §WN17). */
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
    void *reading;
    void *waiters;
    int64_t taken;
    HANDLE handle;
    HANDLE input;
    void *console;
    int pipe;
    int standard;
    int terminal;
    int which;
    int writing;
    int failed;
    int socket;
    /* a pseudo console's: the process started on it, for `foreground` */
    int pid;
} geng_os_handle;

#define GENG_OS_HANDLE_HEADER                                                                   \
    (GENG_HEADER_WORDS(geng_os_handle) | GENG_HEADER_POINTER(geng_os_handle, kept) |             \
     GENG_HEADER_POINTER(geng_os_handle, reading) | GENG_HEADER_POINTER(geng_os_handle, waiters))

static inline geng_os_handle *geng_os_handle_new(HANDLE handle, int pipe) {
    geng_os_handle *h = geng_alloc(sizeof *h, GENG_OS_HANDLE_HEADER);
    h->kept = NULL;
    h->reading = NULL;
    h->waiters = NULL;
    h->taken = 0;
    h->handle = handle;
    h->input = NULL;
    h->console = NULL;
    h->pipe = pipe;
    h->standard = 0;
    h->terminal = 0;
    h->which = -1;
    h->writing = 0;
    h->failed = 0;
    h->socket = 0;
    h->pid = 0;
    return h;
}

static inline geng_cancel geng_os_fail(geng_wait *wait, int code) {
    geng_fail(wait, geng_slot_I4(code));
    return (geng_cancel) {0};
}

static inline geng_cancel geng_os_fail_last(geng_wait *wait) { return geng_os_fail(wait, (int) GetLastError()); }

static inline geng_cancel geng_os_succeed(geng_wait *wait, geng_slot value) {
    geng_succeed(wait, value);
    return (geng_cancel) {0};
}

/* The handle a write on `h` goes to: a terminal's input, or `handle`. */
static inline HANDLE geng_os_write_handle(geng_os_handle *h) { return h->terminal ? h->input : h->handle; }

/* Closes a terminal's pseudo console, if it is still open, on a thread of
 * the system's pool, since closing waits for the console to finish writing
 * (`geng_os_process.c`). */
void geng_os_console_close(geng_os_handle *h);

/* The portable kind's code for a failure about `path` that Windows names less
 * closely (`geng_os_file.c`). */
int geng_os_file_code(const wchar_t *path, DWORD code);

/* `Os.Terminal`'s, for the other files (m4-terminal.md §TU18): the console
 * window's size packed as `columns * 65536 + rows`, or 0; whether the console
 * is raw now (`geng_os_terminal.c`). Whether `Os.Signal` listens for a console
 * control event, which `Os.Terminal`'s handler then leaves to it; and a size
 * record read, which any `onResize` listener is told of, from any thread
 * (`geng_os_signal.c`). */
int32_t geng_os_terminal_packed_size(void);
int geng_os_terminal_raw(void);
int geng_os_signal_takes(DWORD event);
void geng_os_signal_resized(void);

/* The UTF-16 of `path`, or the row fails with why it has none. */
#define GENG_OS_WPATH(name, path, wait)                                     \
    int name##_code = 0;                                                     \
    wchar_t *name = geng_os_wide(path, &name##_code);                        \
    if (name == NULL) return geng_os_fail(wait, name##_code)

#endif
