/* `Os.Internal.Row`'s rows on Windows (geng-lang docs/m4-windows.md §WN16):
 * what kind of failure a Win32 error code is, and the system's words for it.
 * The mapping is Rust's `decode_error_kind` for Windows, as Linux's is its
 * mapping for `errno` (§OS8). */

#include <stdio.h>

#include "geng_os.h"

/* The index of `Os.Error.ErrorKind`'s constructor, in its order. */
enum { NOT_FOUND, PERMISSION_DENIED, ALREADY_EXISTS, NOT_A_DIRECTORY, IS_A_DIRECTORY,
       DIRECTORY_NOT_EMPTY, STORAGE_FULL, INVALID_PATH, CONNECTION_REFUSED, CONNECTION_RESET,
       TIMED_OUT, UNREACHABLE, OTHER };

static int32_t kind(int32_t code) {
    switch (code) {
    case GENG_OS_NUL_IN_PATH:
    case GENG_OS_NOT_WTF8:
    case GENG_OS_SEPARATOR: return INVALID_PATH;
    case ERROR_FILE_NOT_FOUND:
    case ERROR_PATH_NOT_FOUND:
    case ERROR_INVALID_DRIVE:
    case ERROR_BAD_NETPATH:
    case ERROR_BAD_NET_NAME: return NOT_FOUND;
    case ERROR_ACCESS_DENIED:
    case ERROR_PRIVILEGE_NOT_HELD: return PERMISSION_DENIED;
    case ERROR_ALREADY_EXISTS:
    case ERROR_FILE_EXISTS: return ALREADY_EXISTS;
    case ERROR_DIRECTORY: return NOT_A_DIRECTORY;
    case ERROR_DIRECTORY_NOT_SUPPORTED: return IS_A_DIRECTORY;
    case ERROR_DIR_NOT_EMPTY: return DIRECTORY_NOT_EMPTY;
    case ERROR_DISK_FULL:
    case ERROR_HANDLE_DISK_FULL:
    case ERROR_DISK_QUOTA_EXCEEDED: return STORAGE_FULL;
    case ERROR_FILENAME_EXCED_RANGE:
    case ERROR_INVALID_NAME:
    case ERROR_BAD_PATHNAME:
    case ERROR_CANT_RESOLVE_FILENAME: return INVALID_PATH;
    case WSAECONNREFUSED:
    case ERROR_CONNECTION_REFUSED: return CONNECTION_REFUSED;
    case WSAECONNRESET:
    case WSAECONNABORTED:
    case ERROR_NETNAME_DELETED:
    case ERROR_CONNECTION_ABORTED: return CONNECTION_RESET;
    case WSAETIMEDOUT:
    case ERROR_SEM_TIMEOUT: return TIMED_OUT;
    case WSAEHOSTUNREACH:
    case WSAENETUNREACH:
    case WSAENETDOWN:
    case WSATRY_AGAIN:
    case ERROR_HOST_UNREACHABLE:
    case ERROR_NETWORK_UNREACHABLE: return UNREACHABLE;
    case WSAHOST_NOT_FOUND:
    case WSANO_DATA: return NOT_FOUND;
    default: return OTHER;
    }
}

geng_cancel geng_os_error_kind(int32_t code, geng_wait *wait) {
    return geng_os_succeed(wait, geng_slot_I4(kind(code)));
}

static geng_cancel text(geng_wait *wait, const char *s) {
    return geng_os_succeed(wait, geng_slot_P(geng_os_bytes(s, strlen(s))));
}

/* The system's message for the code, in the user's language, without the
 * line break it ends with. */
geng_cancel geng_os_error_detail(int32_t code, geng_wait *wait) {
    if (code == GENG_OS_NUL_IN_PATH) return text(wait, "the path holds a NUL byte");
    if (code == GENG_OS_NOT_WTF8) return text(wait, "the path's bytes are not WTF-8, so it names nothing on Windows");
    if (code == GENG_OS_SEPARATOR) return text(wait, "the prefix holds a separator, so the directory would not be in the temporary directory");
    if (code == GENG_OS_SAME_FILE) return text(wait, "it is the file copied from, which copying would empty");
    if (code == GENG_OS_NO_RANDOM) return text(wait, "the system's random generator failed");
    if (code < GENG_OS_NO_SIGNAL && code > GENG_OS_NO_SIGNAL - 32) {
        int n = GENG_OS_NO_SIGNAL - code;
        const char *name = n == 3    ? "SIGQUIT"
                           : n == 10 ? "SIGUSR1"
                           : n == 12 ? "SIGUSR2"
                           : n == 18 ? "SIGCONT"
                           : n == 20 ? "SIGTSTP"
                           : n == 28 ? "SIGWINCH"
                                     : "that signal";
        char message[96];
        snprintf(message, sizeof message, "Windows has no event for %s, so it cannot be listened for", name);
        return text(wait, message);
    }
    wchar_t *message = NULL;
    DWORD n = FormatMessageW(FORMAT_MESSAGE_ALLOCATE_BUFFER | FORMAT_MESSAGE_FROM_SYSTEM | FORMAT_MESSAGE_IGNORE_INSERTS,
                             NULL, (DWORD) code, 0, (wchar_t *) &message, 0, NULL);
    if (n == 0 || message == NULL) {
        char fallback[48];
        snprintf(fallback, sizeof fallback, "Windows error %ld", (long) code);
        return text(wait, fallback);
    }
    while (n > 0 && (message[n - 1] == L'\r' || message[n - 1] == L'\n' || message[n - 1] == L' ')) n--;
    geng_bytes *b = geng_os_wtf8(message, (ptrdiff_t) n);
    LocalFree(message);
    return geng_os_succeed(wait, geng_slot_P(b));
}
