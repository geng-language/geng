/* `Os.Internal.Row`'s rows (geng-lang docs/m3-os.md §OS19): what kind of
 * failure a row's code is, and the platform's words for it. The mapping is
 * §OS8's, after Rust's `decode_error_kind`, without `WouldBlock` and
 * `Interrupted` (D530): a row waits on `EAGAIN` and retries on `EINTR`, so one
 * that reaches here is a row's bug and is `Other`. */

#include "geng_os.h"

/* The index of `Os.Error.ErrorKind`'s constructor, in its order. */
enum { NOT_FOUND, PERMISSION_DENIED, ALREADY_EXISTS, NOT_A_DIRECTORY, IS_A_DIRECTORY,
       DIRECTORY_NOT_EMPTY, STORAGE_FULL, INVALID_PATH, OTHER };

static int32_t kind(int32_t code) {
    switch (code) {
    case GENG_OS_NUL_IN_PATH: return INVALID_PATH;
    case ENOENT: return NOT_FOUND;
    case EACCES:
    case EPERM: return PERMISSION_DENIED;
    case EEXIST: return ALREADY_EXISTS;
    case ENOTDIR: return NOT_A_DIRECTORY;
    case EISDIR: return IS_A_DIRECTORY;
    case ENOTEMPTY: return DIRECTORY_NOT_EMPTY;
    case ENOSPC:
    case EDQUOT: return STORAGE_FULL;
    case ENAMETOOLONG:
    case ELOOP: return INVALID_PATH;
    default: return OTHER;
    }
}

geng_cancel geng_os_error_kind(int32_t code, geng_wait *wait) {
    return geng_os_succeed(wait, geng_slot_I4(kind(code)));
}

geng_cancel geng_os_error_detail(int32_t code, geng_wait *wait) {
    if (code == GENG_OS_NUL_IN_PATH) {
        const char *text = "the path holds a NUL byte";
        return geng_os_succeed(wait, geng_slot_P(geng_os_bytes(text, strlen(text))));
    }
    /* One thread calls this, so `strerror`'s static buffer is safe. */
    const char *text = strerror(code);
    return geng_os_succeed(wait, geng_slot_P(geng_os_bytes(text, strlen(text))));
}
