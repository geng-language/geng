/* What the native command line asks of Windows that `os` has no function for:
 * the functions of `src/Ext/linux/geng_host.c`. A failure is Linux's number
 * for it, which is what `Host.Failure.named` reads on every platform, and not
 * Windows' own code nor the C library's `errno`, whose numbers differ. */

#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include <string.h>

#include "geng.h"

/* Linux's numbers, by `Host.Failure.named`. */
enum { L_EPERM = 1, L_ENOENT = 2, L_EIO = 5, L_EBADF = 9, L_ENOMEM = 12, L_EACCES = 13, L_EBUSY = 16,
       L_EEXIST = 17, L_EXDEV = 18, L_ENOTDIR = 20, L_EISDIR = 21, L_EINVAL = 22, L_EMFILE = 24,
       L_ENOSPC = 28, L_EROFS = 30, L_EPIPE = 32, L_ENAMETOOLONG = 36, L_ENOTEMPTY = 39, L_ELOOP = 40 };

/* Windows' errors that a file or a process ends with, and the nearest of
 * Linux's. */
static const struct {
    DWORD windows;
    int32_t number;
} errors[] = {
    {ERROR_FILE_NOT_FOUND, L_ENOENT},
    {ERROR_PATH_NOT_FOUND, L_ENOENT},
    {ERROR_INVALID_DRIVE, L_ENOENT},
    {ERROR_BAD_NETPATH, L_ENOENT},
    {ERROR_BAD_NET_NAME, L_ENOENT},
    {ERROR_BAD_PATHNAME, L_ENOENT},
    {ERROR_INVALID_NAME, L_ENOENT},
    {ERROR_ACCESS_DENIED, L_EPERM},
    {ERROR_PRIVILEGE_NOT_HELD, L_EPERM},
    {ERROR_NOACCESS, L_EACCES},
    {ERROR_ELEVATION_REQUIRED, L_EACCES},
    {ERROR_SHARING_VIOLATION, L_EBUSY},
    {ERROR_LOCK_VIOLATION, L_EBUSY},
    {ERROR_ALREADY_EXISTS, L_EEXIST},
    {ERROR_FILE_EXISTS, L_EEXIST},
    {ERROR_NOT_SAME_DEVICE, L_EXDEV},
    {ERROR_DIRECTORY, L_ENOTDIR},
    {ERROR_DIRECTORY_NOT_SUPPORTED, L_EISDIR},
    {ERROR_DIR_NOT_EMPTY, L_ENOTEMPTY},
    {ERROR_INVALID_PARAMETER, L_EINVAL},
    {ERROR_INVALID_HANDLE, L_EBADF},
    {ERROR_TOO_MANY_OPEN_FILES, L_EMFILE},
    {ERROR_NOT_ENOUGH_MEMORY, L_ENOMEM},
    {ERROR_OUTOFMEMORY, L_ENOMEM},
    {ERROR_DISK_FULL, L_ENOSPC},
    {ERROR_HANDLE_DISK_FULL, L_ENOSPC},
    {ERROR_WRITE_PROTECT, L_EROFS},
    {ERROR_BROKEN_PIPE, L_EPIPE},
    {ERROR_NO_DATA, L_EPIPE},
    {ERROR_FILENAME_EXCED_RANGE, L_ENAMETOOLONG},
    {ERROR_CANT_RESOLVE_FILENAME, L_ELOOP},
    {ERROR_CRC, L_EIO},
};

#define ERRORS (sizeof errors / sizeof errors[0])

static geng_cancel done(geng_wait *wait) {
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}

static geng_cancel failed(geng_wait *wait, int32_t number) {
    geng_fail(wait, geng_slot_I4(number));
    return (geng_cancel) {0};
}

static int32_t number_of(DWORD code) {
    for (size_t k = 0; k < ERRORS; k++)
        if (errors[k].windows == code) return errors[k].number;
    return 0;
}

/* A path in UTF-16, or NULL when it is empty, holds a NUL or is not UTF-8.
 * The command line's paths are `String`s, so theirs are always UTF-8. */
static wchar_t *wide(void *path) {
    geng_bytes *b = path;
    if (b->length == 0 || memchr(b->data, 0, (size_t) b->length) != NULL) return NULL;
    /* At most a unit a byte, and the NUL. */
    size_t size = ((size_t) b->length + 1) * sizeof(wchar_t);
    wchar_t *text = geng_alloc_atomic(size, GENG_HEADER_RAW(size));
    int n = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, (const char *) b->data, b->length, text, b->length);
    if (n == 0) return NULL;
    text[n] = 0;
    return text;
}

/* The number of the error the system describes with these words, or 0: `os`
 * keeps an error's words and not its code. The words are in the user's
 * language, and are asked for and trimmed as `geng_os_error_detail` does. */
int32_t geng_host_errno(void *words) {
    geng_bytes *w = words;
    for (size_t k = 0; k < ERRORS; k++) {
        wchar_t message[512];
        char text[2048];
        DWORD n = FormatMessageW(FORMAT_MESSAGE_FROM_SYSTEM | FORMAT_MESSAGE_IGNORE_INSERTS, NULL, errors[k].windows,
                                 0, message, 512, NULL);
        while (n > 0 && (message[n - 1] == L'\r' || message[n - 1] == L'\n' || message[n - 1] == L' ')) n--;
        if (n == 0) continue;
        int length = WideCharToMultiByte(CP_UTF8, 0, message, (int) n, text, (int) sizeof text, NULL, NULL);
        if (length > 0 && length == w->length && memcmp(text, w->data, (size_t) length) == 0) return errors[k].number;
    }
    return 0;
}

/* `mode` is 4 to read, 2 to write and 1 to execute, or 0 to ask only whether
 * it is there. As node's is on Windows, this is whether it is there and, to
 * write, that it is not a read-only file: no bit says a file may be executed. */
geng_cancel geng_host_access(void *path, int32_t mode, geng_wait *wait) {
    wchar_t *p = wide(path);
    if (p == NULL) return failed(wait, L_EINVAL);
    DWORD attributes = GetFileAttributesW(p);
    if (attributes == INVALID_FILE_ATTRIBUTES) return failed(wait, number_of(GetLastError()));
    if ((mode & 2) && (attributes & FILE_ATTRIBUTE_READONLY) && !(attributes & FILE_ATTRIBUTE_DIRECTORY))
        return failed(wait, L_EPERM);
    return done(wait);
}

/* Nothing: a file here has no mode for the copy to be given. */
geng_cancel geng_host_copyMode(void *from, void *to, geng_wait *wait) {
    (void) from;
    (void) to;
    return done(wait);
}

/* Only that it is there: a file's name says whether it may be executed. */
geng_cancel geng_host_makeExecutable(void *path, geng_wait *wait) { return geng_host_access(path, 0, wait); }

/* `Node.getPlatform`: 0 is Linux, 1 Windows and 2 macOS. */
geng_cancel geng_host_platform(geng_wait *wait) {
    geng_succeed(wait, geng_slot_I4(1));
    return (geng_cancel) {0};
}
