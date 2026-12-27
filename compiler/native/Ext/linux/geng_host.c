/* What the native command line asks of Linux that `os` has no function for
 * (geng-lang docs/m4-self-host.md §SH82). A failure is the call's `errno`,
 * which `Host.Failure` makes node's code and words of. */

#define _GNU_SOURCE

#include <errno.h>
#include <fcntl.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#include "geng.h"

static geng_cancel done(geng_wait *wait) {
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}

static geng_cancel failed(geng_wait *wait, int code) {
    geng_fail(wait, geng_slot_I4(code));
    return (geng_cancel) {0};
}

/* A path's bytes as C has them, or NULL when they hold a NUL. */
static const char *cpath(void *path) {
    geng_bytes *b = path;
    if (memchr(b->data, 0, (size_t) b->length) != NULL) return NULL;
    char *text = geng_alloc_atomic((size_t) b->length + 1, GENG_HEADER_BYTES((size_t) b->length + 1));
    memcpy(text, b->data, (size_t) b->length);
    text[b->length] = 0;
    return text;
}

/* The number of the error the system describes with these words, or 0: `os`
 * keeps an error's words and not its number. */
int32_t geng_host_errno(void *words) {
    geng_bytes *w = words;
    for (int code = 1; code < 134; code++) {
        const char *text = strerror(code);
        if (strlen(text) == (size_t) w->length && memcmp(text, w->data, (size_t) w->length) == 0) return code;
    }
    return 0;
}

/* access(2): `mode` is 4 to read, 2 to write and 1 to execute, or 0 to ask
 * only whether it is there. */
geng_cancel geng_host_access(void *path, int32_t mode, geng_wait *wait) {
    const char *p = cpath(path);
    if (p == NULL) return failed(wait, EINVAL);
    return access(p, mode) == 0 ? done(wait) : failed(wait, errno);
}

/* The second file given the first's mode, as node's `copyFile` gives it. */
geng_cancel geng_host_copyMode(void *from, void *to, geng_wait *wait) {
    const char *f = cpath(from), *t = cpath(to);
    struct stat st;
    if (f == NULL || t == NULL) return failed(wait, EINVAL);
    if (stat(f, &st) < 0 || chmod(t, st.st_mode & 07777) < 0) return failed(wait, errno);
    return done(wait);
}
