/* What `os`'s rows share (geng-lang docs/m3-os.md §OS19): making a `Bytes`,
 * making a C string of a path's bytes, and failing with `errno`.
 *
 * A row the platform refuses fails with the code, an `Int`, and nothing else,
 * and `Os.Internal.Row` makes the `Os.Error.Error` of it through
 * `geng_os_error_kind` and `geng_os_error_detail`. A code of their own for
 * what the platform has no code for is negative, and one about the second of
 * a call's two paths has `GENG_OS_SECOND` added. */

#ifndef GENG_OS_H
#define GENG_OS_H

#include <errno.h>
#include <string.h>

#include "geng.h"

/* A path whose bytes hold a NUL, which no C call can be handed: the kind is
 * `InvalidPath`. */
#define GENG_OS_NUL_IN_PATH (-1)

/* Added to a code about the second of a call's two paths. */
#define GENG_OS_SECOND (1 << 20)

/* `n` bytes, uninitialized, in a block Boehm does not scan: the struct's own
 * `data` points into the block, 32 bytes in, which keeps nothing else. */
static inline geng_bytes *geng_os_bytes_alloc(size_t n) {
    geng_bytes *b = geng_alloc_atomic(sizeof *b + n);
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
    char *s = geng_alloc_atomic(n + 1);
    if (n > 0) memcpy(s, p->data, n);
    s[n] = 0;
    return s;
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

#endif
