/* `Os.File`'s rows on Windows (geng-lang docs/m4-windows.md §WN17): D193's
 * convention in C, failing with `GetLastError`'s code (`geng_os.h`).
 *
 * A file on a disk is opened without `FILE_FLAG_OVERLAPPED`, and its calls run
 * in place on the scheduler's thread and answer at once, as Linux's regular
 * file's do (D527). A child's pipe (§OS20) is a named pipe opened overlapped
 * and bound to the loop's completion port: a read or a write is started, and
 * answered when it completes (D1075). A handle that is neither, a standard
 * stream the parent set up (a console, or an anonymous pipe, which cannot be
 * overlapped) or a pipe or a device `open` found, is read on a thread of its
 * own that posts what it read through the same port, and is written in place.
 *
 * A read that loses a race keeps what it took (D1045, `m3-os.md` §OS27). On
 * Linux a read is made only once the descriptor is ready, so a loser has
 * taken nothing unless its answer was ready and unread. On Windows a read is
 * in flight from its start, and one that lost may still complete with bytes:
 * its cancel asks the system to stop it (`CancelIoEx`; a thread's read cannot
 * be stopped), and what it took when it completes is kept on the handle for
 * the next read, in the order the reads took it. A read started while a lost
 * one is still in flight waits for it, so the bytes stay in order.
 *
 * `writable` and `writeSome` (D1049, §OS30) are restated for completions:
 * Windows has no readiness to wait for. A pipe with no write in flight takes
 * what `writeSome` hands it, all of it, and the system writes it when the
 * reader makes room; while a write is in flight it takes nothing. `writable`
 * answers once no write is in flight. A failure of a write nobody waits for is
 * kept, and the next write on the handle answers it. */

#include <stdlib.h>

#include "geng_os.h"

/* after geng_os.h, which puts winsock2.h ahead of windows.h */
#include <aclapi.h>

/* What `read` answers at most, and the buffer `copy` goes through. */
#define CHUNK 65536

static uint8_t chunk[CHUNK];

/* `Os.File.Kind`'s constructors, in order. */
enum { KIND_FILE, KIND_DIRECTORY, KIND_LINK, KIND_OTHER };

/* A FILETIME, in milliseconds since the Unix epoch. */
static int64_t millis(FILETIME t) {
    int64_t ticks = (int64_t) (((uint64_t) t.dwHighDateTime << 32) | t.dwLowDateTime);
    return (ticks - 116444736000000000LL) / 10000;
}

static int64_t kind_of(DWORD attributes, DWORD reparse_tag, DWORD type) {
    if ((attributes & FILE_ATTRIBUTE_REPARSE_POINT) && reparse_tag == IO_REPARSE_TAG_SYMLINK) return KIND_LINK;
    if (attributes & FILE_ATTRIBUTE_DIRECTORY) return KIND_DIRECTORY;
    if (type != FILE_TYPE_DISK && type != FILE_TYPE_UNKNOWN) return KIND_OTHER;
    return KIND_FILE;
}

/* What `Os.File.Metadata` is made from, as on Linux: the kind, the size, and
 * the times of the last change to the contents and the last read, in
 * milliseconds since the epoch. */
static geng_slot metadata_of(HANDLE h, int link) {
    BY_HANDLE_FILE_INFORMATION info;
    if (!GetFileInformationByHandle(h, &info)) {
        /* A console or a pipe has no such information. */
        geng_array *a = geng_array_alloc(4, sizeof(int64_t), 1);
        int64_t *items = geng_array_items(a);
        items[0] = KIND_OTHER;
        items[1] = items[2] = items[3] = 0;
        return geng_slot_P(a);
    }
    DWORD tag = 0;
    if (link && (info.dwFileAttributes & FILE_ATTRIBUTE_REPARSE_POINT)) {
        FILE_ATTRIBUTE_TAG_INFO t;
        if (GetFileInformationByHandleEx(h, FileAttributeTagInfo, &t, sizeof t)) tag = t.ReparseTag;
    }
    geng_array *a = geng_array_alloc(4, sizeof(int64_t), 1);
    int64_t *items = geng_array_items(a);
    items[0] = kind_of(info.dwFileAttributes, tag, GetFileType(h));
    items[1] = (int64_t) (((uint64_t) info.nFileSizeHigh << 32) | info.nFileSizeLow);
    items[2] = millis(info.ftLastWriteTime);
    items[3] = millis(info.ftLastAccessTime);
    return geng_slot_P(a);
}

/* The attributes of what is at `path`, following links, or
 * `INVALID_FILE_ATTRIBUTES`. */
static DWORD attributes_of(const wchar_t *path) {
    WIN32_FILE_ATTRIBUTE_DATA data;
    if (!GetFileAttributesExW(path, GetFileExInfoStandard, &data)) return INVALID_FILE_ATTRIBUTES;
    return data.dwFileAttributes;
}

static int is_directory(const wchar_t *path) {
    DWORD a = attributes_of(path);
    return a != INVALID_FILE_ATTRIBUTES && (a & FILE_ATTRIBUTE_DIRECTORY);
}

/* The portable kind's code for a failure Windows names less closely, as
 * Linux names it (`m3-os.md` §OS8): a file call refused with
 * `ERROR_ACCESS_DENIED` on a directory is `IsADirectory`, and a path not
 * found because a component on the way is a file is `NotADirectory`. */
int geng_os_file_code(const wchar_t *path, DWORD code) {
    if (code == ERROR_ACCESS_DENIED && is_directory(path)) return ERROR_DIRECTORY_NOT_SUPPORTED;
    if (code == ERROR_PATH_NOT_FOUND || code == ERROR_FILE_NOT_FOUND || code == ERROR_DIRECTORY) {
        size_t n = wcslen(path);
        wchar_t *up = malloc((n + 1) * sizeof *up);
        if (up == NULL) return (int) code;
        memcpy(up, path, (n + 1) * sizeof *up);
        for (size_t k = n; k > 0; k--) {
            if (up[k - 1] != L'\\' && up[k - 1] != L'/') continue;
            up[k - 1] = 0;
            DWORD a = attributes_of(up);
            if (a != INVALID_FILE_ATTRIBUTES) {
                free(up);
                return (a & FILE_ATTRIBUTE_DIRECTORY) ? (int) code : ERROR_DIRECTORY;
            }
        }
        free(up);
    }
    return (int) code;
}

static geng_cancel fail_at(geng_wait *wait, const wchar_t *path, int second) {
    return geng_os_fail(wait, geng_os_file_code(path, GetLastError()) + (second ? GENG_OS_SECOND : 0));
}

/* A failure, after closing what the row had open. */
static geng_cancel fail_closing(geng_wait *wait, int code, HANDLE a, HANDLE b) {
    if (a != INVALID_HANDLE_VALUE) CloseHandle(a);
    if (b != INVALID_HANDLE_VALUE) CloseHandle(b);
    return geng_os_fail(wait, code);
}

static const DWORD share_all = FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE;

/* A file opened as POSIX opens one: others may read, write, rename and delete
 * it while it is open. A named pipe's server is let identify this program's
 * user but not act as it (SECURITY_IDENTIFICATION): without it the default
 * lets the server impersonate the user, and a pipe's name is anyone's to
 * take first (m3-os.md §OS40, Dnene75). For any other file the flag means
 * nothing. */
static HANDLE open_file(const wchar_t *path, DWORD access, DWORD disposition, DWORD flags) {
    return CreateFileW(path, access, share_all, NULL, disposition,
                       flags | FILE_ATTRIBUTE_NORMAL | SECURITY_SQOS_PRESENT | SECURITY_IDENTIFICATION, NULL);
}

static int write_all(HANDLE h, const uint8_t *data, size_t left) {
    while (left > 0) {
        DWORD n = 0;
        DWORD ask = left > 0x40000000 ? 0x40000000 : (DWORD) left;
        if (!WriteFile(h, data, ask, &n, NULL)) return -1;
        data += n;
        left -= n;
    }
    return 0;
}

/* A read in place: the count, 0 at the end, or -1 with the error set. A pipe
 * whose writer has gone answers its end. */
static int64_t read_some(HANDLE h, void *into, DWORD most) {
    DWORD n = 0;
    if (ReadFile(h, into, most, &n, NULL)) return n;
    DWORD e = GetLastError();
    if (e == ERROR_BROKEN_PIPE || e == ERROR_HANDLE_EOF) return 0;
    return -1;
}

/* WHOLE FILES */

geng_cancel geng_os_file_readFile(void *path, geng_wait *wait) {
    GENG_OS_WPATH(p, path, wait);
    HANDLE h = open_file(p, GENERIC_READ, OPEN_EXISTING, 0);
    if (h == INVALID_HANDLE_VALUE) return fail_at(wait, p, 0);
    /* a pipe, a console or a device: read through a handle (§OS44) */
    if (GetFileType(h) != FILE_TYPE_DISK) return fail_closing(wait, GENG_OS_STREAM, h, INVALID_HANDLE_VALUE);
    LARGE_INTEGER size;
    if (GetFileSizeEx(h, &size) && size.QuadPart > INT32_MAX) return fail_closing(wait, ERROR_FILE_TOO_LARGE, h, INVALID_HANDLE_VALUE);
    size_t capacity = GetFileSizeEx(h, &size) && size.QuadPart > 0 ? (size_t) size.QuadPart + 1 : 4096;
    geng_bytes *b = geng_os_bytes_alloc(capacity);
    size_t used = 0;
    for (;;) {
        if (used == capacity) {
            geng_bytes *bigger = geng_os_bytes_alloc(capacity * 2);
            memcpy(bigger->data, b->data, used);
            b = bigger;
            capacity *= 2;
        }
        size_t room = capacity - used;
        int64_t n = read_some(h, b->data + used, room > 0x40000000 ? 0x40000000 : (DWORD) room);
        if (n < 0) return fail_closing(wait, (int) GetLastError(), h, INVALID_HANDLE_VALUE);
        if (n == 0) break;
        used += (size_t) n;
        if (used > INT32_MAX) return fail_closing(wait, ERROR_FILE_TOO_LARGE, h, INVALID_HANDLE_VALUE);
    }
    CloseHandle(h);
    b->length = (int32_t) used;
    return geng_os_succeed(wait, geng_slot_P(b));
}

/* `how` is 0 to replace what the file held, 1 to add to its end; either
 * makes the file when there is none. A file replaced is opened and then
 * emptied, not opened with `CREATE_ALWAYS`, which refuses a hidden or a
 * system file the call does not name the attribute of (m3-os.md §OS53, as
 * Rust's `File::create`). */
geng_cancel geng_os_file_writeFile(void *path, void *bytes, int32_t how, geng_wait *wait) {
    GENG_OS_WPATH(p, path, wait);
    geng_bytes *b = bytes;
    HANDLE h = how == 1 ? open_file(p, FILE_APPEND_DATA, OPEN_ALWAYS, 0) : open_file(p, GENERIC_WRITE, OPEN_ALWAYS, 0);
    if (h == INVALID_HANDLE_VALUE) return fail_at(wait, p, 0);
    if (how != 1 && GetFileType(h) == FILE_TYPE_DISK && !SetEndOfFile(h))
        return fail_closing(wait, (int) GetLastError(), h, INVALID_HANDLE_VALUE);
    if (write_all(h, b->data, (size_t) b->length) < 0) return fail_closing(wait, (int) GetLastError(), h, INVALID_HANDLE_VALUE);
    CloseHandle(h);
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* The contents of `from` into `to`, made or emptied, copied through a buffer
 * so that a failure says which path it was about, as Linux's does. `to` is
 * opened without emptying it, so that when it is `from` itself, by another
 * spelling or a link, it is refused whole (m3-os.md §OS46); a file on a
 * disk is emptied after. */
geng_cancel geng_os_file_copy(void *from, void *to, geng_wait *wait) {
    GENG_OS_WPATH(source, from, wait);
    int target_code = 0;
    wchar_t *target = geng_os_wide(to, &target_code);
    if (target == NULL) return geng_os_fail(wait, target_code + GENG_OS_SECOND);
    HANDLE in = open_file(source, GENERIC_READ, OPEN_EXISTING, 0);
    if (in == INVALID_HANDLE_VALUE) return fail_at(wait, source, 0);
    HANDLE out = open_file(target, GENERIC_WRITE, OPEN_ALWAYS, 0);
    if (out == INVALID_HANDLE_VALUE) {
        int code = geng_os_file_code(target, GetLastError());
        return fail_closing(wait, code + GENG_OS_SECOND, in, INVALID_HANDLE_VALUE);
    }
    BY_HANDLE_FILE_INFORMATION a, b;
    if (GetFileInformationByHandle(in, &a) && GetFileInformationByHandle(out, &b) && a.dwVolumeSerialNumber == b.dwVolumeSerialNumber &&
        a.nFileIndexHigh == b.nFileIndexHigh && a.nFileIndexLow == b.nFileIndexLow)
        return fail_closing(wait, GENG_OS_SAME_FILE + GENG_OS_SECOND, in, out);
    if (GetFileType(out) == FILE_TYPE_DISK && !SetEndOfFile(out)) return fail_closing(wait, (int) GetLastError() + GENG_OS_SECOND, in, out);
    for (;;) {
        int64_t n = read_some(in, chunk, CHUNK);
        if (n < 0) return fail_closing(wait, (int) GetLastError(), in, out);
        if (n == 0) break;
        if (write_all(out, chunk, (size_t) n) < 0) return fail_closing(wait, (int) GetLastError() + GENG_OS_SECOND, in, out);
    }
    CloseHandle(in);
    CloseHandle(out);
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* Whether a failed replacement may do better in a moment: Windows refuses to
 * replace a file while any process has it open, however it is shared, where
 * Linux replaces it. A read-only file and a directory are refused for good. */
static int replaced_soon(const wchar_t *target, DWORD code) {
    if (code != ERROR_ACCESS_DENIED && code != ERROR_SHARING_VIOLATION) return 0;
    DWORD attributes = GetFileAttributesW(target);
    return attributes != INVALID_FILE_ATTRIBUTES && !(attributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_READONLY));
}

/* MoveFileExW: a file or a directory, replacing a file at `to`. A failure is
 * reported as the first path's, as Linux's rename(2) is. One about a file that
 * is open is tried again for some tens of milliseconds, so that two programs
 * that replace and read one file, as two builds do the compiler's cache, do
 * not fail each other. FILE_RENAME_FLAG_POSIX_SEMANTICS replaces an open file
 * at once, but a program that opens it meanwhile can find none there. */
geng_cancel geng_os_file_move(void *from, void *to, geng_wait *wait) {
    GENG_OS_WPATH(source, from, wait);
    int target_code = 0;
    wchar_t *target = geng_os_wide(to, &target_code);
    if (target == NULL) return geng_os_fail(wait, target_code + GENG_OS_SECOND);
    for (int tries = 0; !MoveFileExW(source, target, MOVEFILE_REPLACE_EXISTING); tries++) {
        DWORD code = GetLastError();
        if (tries == 40 || !replaced_soon(target, code)) {
            SetLastError(code);
            return fail_at(wait, source, 0);
        }
        Sleep(tries < 10 ? 0 : 1);
    }
    return geng_os_succeed(wait, geng_slot_U(0));
}

geng_cancel geng_os_file_remove(void *path, geng_wait *wait) {
    GENG_OS_WPATH(p, path, wait);
    if (!DeleteFileW(p)) return fail_at(wait, p, 0);
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* What is at `path`, opened only to be described: a directory too, and a
 * link itself unless `follow`. As every open here, at the identification
 * level, so that a named pipe at the path cannot act as this program
 * (SECURITY_SQOS_PRESENT, m3-os.md §OS40; a security review's N3, which
 * found it on `open_file` alone). */
static HANDLE open_to_describe(const wchar_t *path, int follow) {
    return CreateFileW(path, FILE_READ_ATTRIBUTES, share_all, NULL, OPEN_EXISTING,
                       FILE_FLAG_BACKUP_SEMANTICS | (follow ? 0 : FILE_FLAG_OPEN_REPARSE_POINT) | SECURITY_SQOS_PRESENT |
                           SECURITY_IDENTIFICATION,
                       NULL);
}

/* `follow` is 1 to describe what a link leads to, 0 the link itself. */
geng_cancel geng_os_file_metadata(void *path, int32_t follow, geng_wait *wait) {
    GENG_OS_WPATH(p, path, wait);
    HANDLE h = open_to_describe(p, follow);
    if (h == INVALID_HANDLE_VALUE) return fail_at(wait, p, 0);
    geng_slot m = metadata_of(h, !follow);
    CloseHandle(h);
    return geng_os_succeed(wait, m);
}

/* A time in milliseconds since the Unix epoch as a FILETIME, 0 when there is
 * none: before 1601, or past what 63 bits of ticks hold. */
static int filetime_of(int64_t ms, FILETIME *t) {
    if (ms < -11644473600000LL || ms > (INT64_MAX - 116444736000000000LL) / 10000) return 0;
    uint64_t ticks = (uint64_t) (ms * 10000 + 116444736000000000LL);
    t->dwLowDateTime = (DWORD) ticks;
    t->dwHighDateTime = (DWORD) (ticks >> 32);
    return 1;
}

/* `which` is 1 to set the time of the last change, 2 the last read, 3 both;
 * the one not set is left as it is, which SetFileTime's NULL says (m3-os.md
 * §OS39). Following links, and a directory too. */
geng_cancel geng_os_file_setTimes(void *path, int64_t modified, int64_t accessed, int32_t which, geng_wait *wait) {
    GENG_OS_WPATH(p, path, wait);
    FILETIME m, a;
    if (((which & 1) && !filetime_of(modified, &m)) || ((which & 2) && !filetime_of(accessed, &a)))
        return geng_os_fail(wait, ERROR_INVALID_PARAMETER);
    HANDLE h = CreateFileW(p, FILE_WRITE_ATTRIBUTES, share_all, NULL, OPEN_EXISTING,
                           FILE_FLAG_BACKUP_SEMANTICS | SECURITY_SQOS_PRESENT | SECURITY_IDENTIFICATION, NULL);
    if (h == INVALID_HANDLE_VALUE) return fail_at(wait, p, 0);
    BOOL ok = SetFileTime(h, NULL, (which & 2) ? &a : NULL, (which & 1) ? &m : NULL);
    DWORD e = GetLastError();
    CloseHandle(h);
    if (!ok) return geng_os_fail(wait, geng_os_file_code(p, e));
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* 1 when something is there, following links; 0 when nothing is, which is
 * also when a directory on the way is a file. */
geng_cancel geng_os_file_exists(void *path, geng_wait *wait) {
    GENG_OS_WPATH(p, path, wait);
    HANDLE h = open_to_describe(p, 1);
    if (h != INVALID_HANDLE_VALUE) {
        CloseHandle(h);
        return geng_os_succeed(wait, geng_slot_I4(1));
    }
    DWORD e = GetLastError();
    if (e == ERROR_FILE_NOT_FOUND || e == ERROR_PATH_NOT_FOUND || e == ERROR_DIRECTORY || e == ERROR_INVALID_NAME)
        return geng_os_succeed(wait, geng_slot_I4(0));
    return geng_os_fail(wait, (int) e);
}

/* The path the system has for what `path` names, links followed. It is
 * verbatim (`\\?\C:\x`, `\\?\UNC\server\share\x`), as Rust's `canonicalize`
 * answers on Windows: the one form that names that file whatever its name
 * holds, and `Os.Path` reads it (D1087). */
geng_cancel geng_os_file_realPath(void *path, geng_wait *wait) {
    GENG_OS_WPATH(p, path, wait);
    HANDLE h = open_to_describe(p, 1);
    if (h == INVALID_HANDLE_VALUE) return fail_at(wait, p, 0);
    DWORD size = GetFinalPathNameByHandleW(h, NULL, 0, FILE_NAME_NORMALIZED | VOLUME_NAME_DOS);
    wchar_t *real = size == 0 ? NULL : geng_alloc_atomic((size + 1) * sizeof *real, GENG_HEADER_RAW((size + 1) * sizeof *real));
    DWORD n = real == NULL ? 0 : GetFinalPathNameByHandleW(h, real, size + 1, FILE_NAME_NORMALIZED | VOLUME_NAME_DOS);
    DWORD e = GetLastError();
    CloseHandle(h);
    if (n == 0 || n > size) return geng_os_fail(wait, (int) (n == 0 ? e : ERROR_INSUFFICIENT_BUFFER));
    return geng_os_succeed(wait, geng_slot_P(geng_os_wtf8(real, (ptrdiff_t) n)));
}

/* HANDLES */

/* A read or a write that is waiting on the system: what it answers, the
 * operation in flight (malloc's, not the collector's), and for a read that
 * was cancelled, whether it was, and the read started after it, which waits
 * for it. Its header names its pointers, written through the write barrier
 * (D565). */
typedef struct pending {
    geng_os_handle *handle;
    geng_bytes *bytes;
    geng_wait *wait;
    struct pending *successor;
    struct pending *next;
    geng_overlapped *op;
    int64_t seq;
    int32_t cancelled;
    int32_t pad;
} pending;

#define PENDING_HEADER                                                                                        \
    (GENG_HEADER_WORDS(pending) | GENG_HEADER_POINTER(pending, handle) | GENG_HEADER_POINTER(pending, bytes) |   \
     GENG_HEADER_POINTER(pending, wait) | GENG_HEADER_POINTER(pending, successor) |                            \
     GENG_HEADER_POINTER(pending, next))

static pending *pending_new(geng_os_handle *h, geng_wait *wait) {
    pending *p = geng_alloc(sizeof *p, PENDING_HEADER);
    *p = (pending) {.handle = h, .wait = wait};
    return p;
}

static void set_reading(geng_os_handle *h, pending *p) {
    h->reading = p;
    geng_write_barrier(h, &h->reading, p);
}

/* Bytes a read took and gave back (D1045): kept on the handle in the order
 * the reads took them, unless the handle has been closed since. */
static void keep(geng_os_handle *h, int64_t seq, void *bytes) {
    if (h->handle == NULL) return;
    geng_os_kept *k = geng_alloc(sizeof *k, GENG_OS_KEPT_HEADER);
    *k = (geng_os_kept) {.next = NULL, .bytes = bytes, .seq = seq};
    geng_os_kept *before = NULL, *after = h->kept;
    while (after != NULL && after->seq < seq) {
        before = after;
        after = after->next;
    }
    k->next = after;
    geng_write_barrier(k, &k->next, after);
    if (before == NULL) {
        h->kept = k;
        geng_write_barrier(h, &h->kept, k);
    } else {
        before->next = k;
        geng_write_barrier(before, &before->next, k);
    }
}

static void read_given_back(void *env, geng_slot bytes) {
    pending *p = env;
    keep(p->handle, p->seq, geng_get_P(bytes));
}

static void answer_read(pending *p, void *bytes) {
    geng_succeed_giving_back(p->wait, geng_slot_P(bytes), read_given_back, p);
}

/* What a file's reads kept is ahead of where the program has read, and the
 * handle's position is past it: before a seek, a write or a new length, the
 * position goes back over it and it is dropped. A pipe's stays. */
static void unkeep(geng_os_handle *h) {
    if (h->kept == NULL || h->pipe || h->standard) return;
    int64_t length = 0;
    for (geng_os_kept *k = h->kept; k != NULL; k = k->next) length += ((geng_bytes *) k->bytes)->length;
    LARGE_INTEGER back = {.QuadPart = -length};
    if (h->handle != NULL) SetFilePointerEx(h->handle, back, NULL, FILE_CURRENT);
    h->kept = NULL;
}

/* Whether a read waiting behind `p` still wants an answer. */
static pending *live_successor(pending *p) {
    for (pending *s = p->successor; s != NULL; s = s->successor)
        if (!s->cancelled) return s;
    return NULL;
}

/* An operation in flight counts for the stall rule while anything still
 * waits on it: its own read, or one behind it. */
static void requiet(pending *p) {
    if (p->op != NULL) geng_overlapped_quiet(p->op, p->cancelled && live_successor(p) == NULL);
}

static void start_read(pending *p);

/* The answer from what the handle kept, if it kept any. */
static int answer_kept(pending *p) {
    geng_os_handle *h = p->handle;
    geng_os_kept *k = h->kept;
    if (k == NULL || h->handle == NULL) return 0;
    h->kept = k->next;
    geng_write_barrier(h, &h->kept, k->next);
    p->seq = k->seq;
    answer_read(p, k->bytes);
    return 1;
}

/* A read that ends without taking anything answers `p` with what the error
 * means: the end, a failure, or nothing at all for one that was cancelled. */
static void read_finished(pending *p, uint8_t *buffer, uint32_t bytes, uint32_t error) {
    geng_os_handle *h = p->handle;
    int end = error == ERROR_BROKEN_PIPE || error == ERROR_HANDLE_EOF || error == ERROR_NO_DATA || (error == 0 && bytes == 0);
    int took = error == 0 && bytes > 0;
    if (!p->cancelled) {
        if (took || end) {
            p->seq = h->taken++;
            answer_read(p, geng_os_bytes(buffer, took ? bytes : 0));
        } else {
            geng_os_fail(p->wait, (int) error);
        }
    } else if (took) {
        keep(h, h->taken++, geng_os_bytes(buffer, bytes));
    }
}

static void read_done(void *env, uint8_t *buffer, uint32_t bytes, uint32_t error) {
    pending *p = env;
    geng_os_handle *h = p->handle;
    p->op = NULL;
    if (h->reading == p) set_reading(h, NULL);
    read_finished(p, buffer, bytes, error);
    pending *next = live_successor(p);
    if (next != NULL && !answer_kept(next)) start_read(next);
}

typedef struct thread_read {
    geng_overlapped *op;
    HANDLE handle;
} thread_read;

/* A console's input, read as UTF-16 and answered as UTF-8 (Dnene2), so that
 * what is typed reads as typed whatever the console's code page; `ReadFile`
 * would answer the code page's bytes, and `?` for what it cannot hold. At
 * most `CHUNK / 3` units are read, since each becomes at most three bytes (a
 * surrogate pair, two units, becomes four). A high surrogate that ends a
 * read is held back for the next one, and a read that would answer nothing
 * else reads again. One lock covers the held unit, since two handles may
 * read the one console.
 *
 * As `ReadFile` does on a console, a read whose first character is Ctrl-Z
 * answers the end. A read Ctrl-C or Ctrl-Break interrupts answers no
 * characters and `ERROR_OPERATION_ABORTED`; a program the event did not end
 * listens for it, and the read starts again, as a read interrupted by a
 * signal is restarted on Linux. */
static SRWLOCK console_lock = SRWLOCK_INIT;
static wchar_t console_held;

static BOOL read_console(HANDLE handle, uint8_t *into, DWORD *n) {
    enum { ROOM = CHUNK / 3 };
    wchar_t *wide = malloc(ROOM * sizeof *wide);
    if (wide == NULL) {
        SetLastError(ERROR_NOT_ENOUGH_MEMORY);
        return FALSE;
    }
    BOOL ok = TRUE;
    DWORD at = 0;
    AcquireSRWLockExclusive(&console_lock);
    if (console_held != 0) {
        wide[at++] = console_held;
        console_held = 0;
    }
    for (;;) {
        DWORD got = 0;
        SetLastError(0);
        if (!ReadConsoleW(handle, wide + at, ROOM - at, &got, NULL)) {
            ok = FALSE;
            break;
        }
        if (got == 0) {
            if (GetLastError() == ERROR_OPERATION_ABORTED) continue;
            break;
        }
        if (at == 0 && wide[0] == 0x1A) break;
        at += got;
        if (IS_HIGH_SURROGATE(wide[at - 1])) {
            console_held = wide[--at];
            if (at == 0) continue;
        }
        break;
    }
    ReleaseSRWLockExclusive(&console_lock);
    DWORD error = GetLastError();
    int bytes = 0;
    if (ok && at > 0) {
        bytes = WideCharToMultiByte(CP_UTF8, 0, wide, (int) at, (char *) into, CHUNK, NULL, NULL);
        if (bytes == 0) {
            ok = FALSE;
            error = GetLastError();
        }
    }
    free(wide);
    *n = (DWORD) bytes;
    if (!ok) SetLastError(error);
    return ok;
}

/* A raw console's input (`Os.Terminal.makeRaw`, m4-terminal.md §TU18), read
 * as the libraries read it (§TU16.4): `INPUT_RECORD`s, since `ReadConsoleW`
 * drops the size events. With `ENABLE_VIRTUAL_TERMINAL_INPUT` each key-down
 * record's `uChar` is one UTF-16 unit of what a Unix terminal would send,
 * repeated `wRepeatCount` times; Ctrl-C is the unit 03 and Ctrl-Z 1A, and
 * neither ends anything. A size record is handed to `Os.Terminal.onResize`'s
 * listeners (`geng_os_signal_resized`) and read past. Records that give no
 * unit (key-up, focus, menu, mouse) are read past too, and the read waits for
 * one that does. The held high surrogate is `read_console`'s. */
static BOOL read_console_raw(HANDLE handle, uint8_t *into, DWORD *n) {
    enum { ROOM = CHUNK / 3, RECORDS = 128 };
    wchar_t *wide = malloc(ROOM * sizeof *wide);
    INPUT_RECORD *records = malloc(RECORDS * sizeof *records);
    if (wide == NULL || records == NULL) {
        free(wide);
        free(records);
        SetLastError(ERROR_NOT_ENOUGH_MEMORY);
        return FALSE;
    }
    BOOL ok = TRUE;
    DWORD at = 0;
    AcquireSRWLockExclusive(&console_lock);
    if (console_held != 0) {
        wide[at++] = console_held;
        console_held = 0;
    }
    while (ok) {
        /* At most what the units left could take, a record repeating none. */
        DWORD most = ROOM - at < RECORDS ? ROOM - at : RECORDS;
        DWORD got = 0;
        if (!ReadConsoleInputW(handle, records, most, &got)) {
            ok = FALSE;
            break;
        }
        for (DWORD i = 0; i < got; i++) {
            INPUT_RECORD *r = &records[i];
            if (r->EventType == WINDOW_BUFFER_SIZE_EVENT) {
                geng_os_signal_resized();
                continue;
            }
            if (r->EventType != KEY_EVENT || !r->Event.KeyEvent.bKeyDown) continue;
            wchar_t unit = r->Event.KeyEvent.uChar.UnicodeChar;
            if (unit == 0) continue;
            WORD times = r->Event.KeyEvent.wRepeatCount > 0 ? r->Event.KeyEvent.wRepeatCount : 1;
            for (WORD k = 0; k < times && at < ROOM; k++) wide[at++] = unit;
        }
        if (at > 0 && IS_HIGH_SURROGATE(wide[at - 1])) console_held = wide[--at];
        if (at > 0) break;
    }
    ReleaseSRWLockExclusive(&console_lock);
    DWORD error = GetLastError();
    int bytes = 0;
    if (ok && at > 0) {
        bytes = WideCharToMultiByte(CP_UTF8, 0, wide, (int) at, (char *) into, CHUNK, NULL, NULL);
        if (bytes == 0) {
            ok = FALSE;
            error = GetLastError();
        }
    }
    free(wide);
    free(records);
    *n = (DWORD) bytes;
    if (!ok) SetLastError(error);
    return ok;
}

/* A standard handle's read, on a thread of its own: blocking, then posted. */
static void *read_on_thread(void *arg) {
    thread_read *t = arg;
    DWORD n = 0;
    DWORD mode;
    BOOL ok = !GetConsoleMode(t->handle, &mode)
        ? ReadFile(t->handle, geng_overlapped_buffer(t->op), CHUNK, &n, NULL)
        : geng_os_terminal_raw() ? read_console_raw(t->handle, geng_overlapped_buffer(t->op), &n)
                                 : read_console(t->handle, geng_overlapped_buffer(t->op), &n);
    geng_overlapped_post(t->op, n, ok ? 0 : GetLastError());
    free(t);
    return NULL;
}

static void start_read(pending *p) {
    geng_os_handle *h = p->handle;
    if (h->handle == NULL) {
        geng_os_fail(p->wait, ERROR_INVALID_HANDLE);
        return;
    }
    geng_overlapped *op = geng_overlapped_new(CHUNK, read_done, p);
    p->op = op;
    set_reading(h, p);
    if (h->pipe) {
        if (!ReadFile(h->handle, geng_overlapped_buffer(op), CHUNK, NULL, geng_overlapped_os(op))) {
            DWORD e = GetLastError();
            if (e != ERROR_IO_PENDING) {
                p->op = NULL;
                set_reading(h, NULL);
                geng_overlapped_drop(op);
                read_finished(p, NULL, 0, e);
            }
        }
        return;
    }
    thread_read *t = malloc(sizeof *t);
    if (t == NULL) geng_crash("out of memory for a read");
    t->op = op;
    t->handle = h->handle;
    if (geng_thread_start(read_on_thread, t) != 0) {
        free(t);
        p->op = NULL;
        set_reading(h, NULL);
        geng_overlapped_drop(op);
        geng_os_fail(p->wait, ERROR_NOT_ENOUGH_MEMORY);
    }
}

static geng_task *read_stop(void *env) {
    pending *p = env;
    p->cancelled = 1;
    if (p->op != NULL) {
        if (p->handle->pipe && p->handle->handle != NULL) CancelIoEx(p->handle->handle, geng_overlapped_os(p->op));
        requiet(p);
    } else if (p->handle->reading != NULL) {
        requiet(p->handle->reading);
    }
    return NULL;
}

/* The next piece, at most `CHUNK` bytes, and none at the end. */
geng_cancel geng_os_file_read(void *handle, geng_wait *wait) {
    geng_os_handle *h = handle;
    if (h->handle == NULL) return geng_os_fail(wait, ERROR_INVALID_HANDLE);
    pending *p = pending_new(h, wait);
    if (answer_kept(p)) return (geng_cancel) {0};
    if (!h->pipe && !h->standard) {
        int64_t n = read_some(h->handle, chunk, CHUNK);
        if (n < 0) return geng_os_fail(wait, (int) GetLastError());
        p->seq = h->taken++;
        answer_read(p, geng_os_bytes(chunk, (size_t) n));
        return (geng_cancel) {0};
    }
    pending *in_flight = h->reading;
    if (in_flight != NULL) {
        /* A read that lost is still in flight: this one waits behind it. */
        pending *last = in_flight;
        while (last->successor != NULL) last = last->successor;
        last->successor = p;
        geng_write_barrier(last, &last->successor, p);
        requiet(in_flight);
        return (geng_cancel) {read_stop, p};
    }
    start_read(p);
    return (geng_cancel) {read_stop, p};
}

/* Every writable waiter answered, once no write is in flight. */
static void writes_drained(geng_os_handle *h) {
    if (h->writing > 0) return;
    pending *w = h->waiters;
    h->waiters = NULL;
    for (; w != NULL; w = w->next)
        if (!w->cancelled) geng_os_succeed(w->wait, geng_slot_U(0));
}

static void write_done(void *env, uint8_t *buffer, uint32_t bytes, uint32_t error) {
    (void) buffer;
    (void) bytes;
    pending *p = env;
    geng_os_handle *h = p->handle;
    p->op = NULL;
    h->writing--;
    if (!p->cancelled) {
        if (error != 0) geng_os_fail(p->wait, (int) error);
        else geng_os_succeed(p->wait, geng_slot_U(0));
    }
    writes_drained(h);
}

/* `writeSome`'s write, which nobody waits for: a failure is kept for the
 * next write. */
static void unwaited_done(void *env, uint8_t *buffer, uint32_t bytes, uint32_t error) {
    (void) buffer;
    (void) bytes;
    geng_os_handle *h = env;
    h->writing--;
    if (error != 0 && error != ERROR_OPERATION_ABORTED && h->failed == 0) h->failed = (int) error;
    writes_drained(h);
}

/* The whole of `b` written on a pipe, overlapped; 0, or the system's error
 * when it could not be started. */
static DWORD start_write(geng_os_handle *h, geng_bytes *b, geng_overlapped_done done, void *env, geng_overlapped **started) {
    geng_overlapped *op = geng_overlapped_new((size_t) b->length, done, env);
    if (b->length > 0) memcpy(geng_overlapped_buffer(op), b->data, (size_t) b->length);
    if (!WriteFile(geng_os_write_handle(h), geng_overlapped_buffer(op), (DWORD) b->length, NULL, geng_overlapped_os(op))) {
        DWORD e = GetLastError();
        if (e != ERROR_IO_PENDING) {
            geng_overlapped_drop(op);
            return e;
        }
    }
    h->writing++;
    *started = op;
    return 0;
}

static geng_task *write_stop(void *env) {
    pending *p = env;
    p->cancelled = 1;
    if (p->op != NULL) {
        if (p->handle->handle != NULL) CancelIoEx(geng_os_write_handle(p->handle), geng_overlapped_os(p->op));
        geng_overlapped_quiet(p->op, 1);
    }
    return NULL;
}

/* A failure an unwaited write left, taken. */
static int take_failure(geng_os_handle *h) {
    int failed = h->failed;
    h->failed = 0;
    return failed;
}

geng_cancel geng_os_file_write(void *handle, void *bytes, geng_wait *wait) {
    geng_os_handle *h = handle;
    geng_bytes *b = bytes;
    if (h->handle == NULL) return geng_os_fail(wait, ERROR_INVALID_HANDLE);
    unkeep(h);
    int failed = take_failure(h);
    if (failed) return geng_os_fail(wait, failed);
    if (h->standard && (h->which == 1 || h->which == 2)) {
        int e = geng_std_write(h->which, b->data, (size_t) b->length);
        if (e != 0) return geng_os_fail(wait, e);
        return geng_os_succeed(wait, geng_slot_U(0));
    }
    if (!h->pipe) {
        if (write_all(h->handle, b->data, (size_t) b->length) < 0) return geng_os_fail_last(wait);
        return geng_os_succeed(wait, geng_slot_U(0));
    }
    pending *p = pending_new(h, wait);
    p->bytes = b;
    geng_overlapped *op = NULL;
    DWORD e = start_write(h, b, write_done, p, &op);
    if (e != 0) return geng_os_fail(wait, (int) e);
    p->op = op;
    return (geng_cancel) {write_stop, p};
}

/* D1049 restated for completions: a pipe with no write in flight takes all
 * of it, and the system writes it as the reader makes room; one with a write
 * in flight takes none. A file takes all of it in place. */
geng_cancel geng_os_file_writeSome(void *handle, void *bytes, geng_wait *wait) {
    geng_os_handle *h = handle;
    geng_bytes *b = bytes;
    if (h->handle == NULL) return geng_os_fail(wait, ERROR_INVALID_HANDLE);
    unkeep(h);
    int failed = take_failure(h);
    if (failed) return geng_os_fail(wait, failed);
    if (h->standard && (h->which == 1 || h->which == 2)) {
        int e = geng_std_write(h->which, b->data, (size_t) b->length);
        if (e != 0) return geng_os_fail(wait, e);
        return geng_os_succeed(wait, geng_slot_I4(b->length));
    }
    if (!h->pipe) {
        if (write_all(h->handle, b->data, (size_t) b->length) < 0) return geng_os_fail_last(wait);
        return geng_os_succeed(wait, geng_slot_I4(b->length));
    }
    if (h->writing > 0 || b->length == 0) return geng_os_succeed(wait, geng_slot_I4(0));
    geng_overlapped *op = NULL;
    DWORD e = start_write(h, b, unwaited_done, h, &op);
    if (e != 0) return geng_os_fail(wait, (int) e);
    return geng_os_succeed(wait, geng_slot_I4(b->length));
}

static geng_task *writable_stop(void *env) {
    pending *p = env;
    p->cancelled = 1;
    return NULL;
}

/* D1049 restated: answers once no write is in flight, at once if none is. */
geng_cancel geng_os_file_writable(void *handle, geng_wait *wait) {
    geng_os_handle *h = handle;
    if (h->handle == NULL) return geng_os_fail(wait, ERROR_INVALID_HANDLE);
    if (!h->pipe || h->writing == 0) return geng_os_succeed(wait, geng_slot_U(0));
    pending *w = pending_new(h, wait);
    w->next = h->waiters;
    geng_write_barrier(w, &w->next, h->waiters);
    h->waiters = w;
    geng_write_barrier(h, &h->waiters, w);
    return (geng_cancel) {writable_stop, w};
}

/* `whence` is `Os.File.Position`'s constructor: from the start, from where
 * the handle is, from the end. Answers where the handle is now. */
geng_cancel geng_os_file_seek(void *handle, int32_t whence, int64_t offset, geng_wait *wait) {
    geng_os_handle *h = handle;
    if (h->handle == NULL) return geng_os_fail(wait, ERROR_INVALID_HANDLE);
    unkeep(h);
    LARGE_INTEGER to = {.QuadPart = offset}, at;
    if (!SetFilePointerEx(h->handle, to, &at, whence == 0 ? FILE_BEGIN : whence == 1 ? FILE_CURRENT : FILE_END))
        return geng_os_fail_last(wait);
    return geng_os_succeed(wait, geng_slot_I8(at.QuadPart));
}

/* The file made `length` long, the handle's position left where it was, as
 * ftruncate(2) leaves it. */
geng_cancel geng_os_file_setLength(void *handle, int64_t length, geng_wait *wait) {
    geng_os_handle *h = handle;
    if (h->handle == NULL) return geng_os_fail(wait, ERROR_INVALID_HANDLE);
    unkeep(h);
    FILE_END_OF_FILE_INFO end = {.EndOfFile = {.QuadPart = length}};
    if (!SetFileInformationByHandle(h->handle, FileEndOfFileInfo, &end, sizeof end)) return geng_os_fail_last(wait);
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* An exclusive lock on the whole file, taken without waiting (m3-os.md
 * §OS35): 1 when taken, 0 when another handle holds one. Windows lets a
 * handle's locks go when it closes or its process ends. The lock also keeps
 * other handles from reading or writing the bytes it covers, so a lock is
 * best taken on a file kept for it. */
geng_cancel geng_os_file_tryLock(void *handle, geng_wait *wait) {
    geng_os_handle *h = handle;
    if (h->handle == NULL) return geng_os_fail(wait, ERROR_INVALID_HANDLE);
    OVERLAPPED at = {0};
    if (LockFileEx(h->handle, LOCKFILE_EXCLUSIVE_LOCK | LOCKFILE_FAIL_IMMEDIATELY, 0, MAXDWORD, MAXDWORD, &at))
        return geng_os_succeed(wait, geng_slot_I4(1));
    DWORD e = GetLastError();
    if (e == ERROR_LOCK_VIOLATION || e == ERROR_SHARING_VIOLATION) return geng_os_succeed(wait, geng_slot_I4(0));
    return geng_os_fail(wait, e);
}

geng_cancel geng_os_file_handleMetadata(void *handle, geng_wait *wait) {
    geng_os_handle *h = handle;
    if (h->handle == NULL) return geng_os_fail(wait, ERROR_INVALID_HANDLE);
    return geng_os_succeed(wait, metadata_of(h->handle, 0));
}

/* A token's information of `class` (TokenUser, TokenOwner), malloc'd, or
 * NULL with the error set. */
static void *token_info(HANDLE token, TOKEN_INFORMATION_CLASS class) {
    DWORD size = 0;
    GetTokenInformation(token, class, NULL, 0, &size);
    void *info = size > 0 ? malloc(size) : NULL;
    if (info == NULL) {
        SetLastError(ERROR_NOT_ENOUGH_MEMORY);
        return NULL;
    }
    if (!GetTokenInformation(token, class, info, size, &size)) {
        DWORD e = GetLastError();
        free(info);
        SetLastError(e);
        return NULL;
    }
    return info;
}

/* Who owns what a handle has open (§OS40): 0 this process's user, 1 the
 * system (LocalSystem), 2 the Administrators group, 3 another account. This
 * user is the token's user, or the owner the token gives what it makes: an
 * elevated administrator's is the Administrators group, so a file it makes
 * is its own. A pipe is a kernel object; a file on a disk is asked the
 * same way. */
geng_cancel geng_os_file_owner(void *handle, geng_wait *wait) {
    geng_os_handle *h = handle;
    if (h->handle == NULL) return geng_os_fail(wait, ERROR_INVALID_HANDLE);
    PSID owner = NULL;
    PSECURITY_DESCRIPTOR sd = NULL;
    DWORD e = GetSecurityInfo(h->handle, SE_KERNEL_OBJECT, OWNER_SECURITY_INFORMATION, &owner, NULL, NULL, NULL, &sd);
    if (e != ERROR_SUCCESS) return geng_os_fail(wait, (int) e);
    HANDLE token = NULL;
    if (!OpenProcessToken(GetCurrentProcess(), TOKEN_QUERY, &token)) {
        e = GetLastError();
        LocalFree(sd);
        return geng_os_fail(wait, (int) e);
    }
    TOKEN_USER *user = token_info(token, TokenUser);
    TOKEN_OWNER *made = user == NULL ? NULL : token_info(token, TokenOwner);
    if (made == NULL) {
        e = GetLastError();
        free(user);
        CloseHandle(token);
        LocalFree(sd);
        return geng_os_fail(wait, (int) e);
    }
    int32_t who = 3;
    if (owner != NULL && IsValidSid(owner)) {
        if (EqualSid(owner, user->User.Sid) || EqualSid(owner, made->Owner)) who = 0;
        else if (IsWellKnownSid(owner, WinLocalSystemSid)) who = 1;
        else if (IsWellKnownSid(owner, WinBuiltinAdministratorsSid)) who = 2;
    }
    free(made);
    free(user);
    CloseHandle(token);
    LocalFree(sd);
    return geng_os_succeed(wait, geng_slot_I4(who));
}

/* `access` is `Os.File.Access`'s constructor: 0 to read, 1 to write, 2 both.
 * `creation` is `Os.File.Creation`'s, for writing: 0 the file must exist, 1
 * it is made if it does not, 2 it is made or emptied, 3 it must not exist. A
 * pipe or a device `open` found is read on a thread, as a standard handle is,
 * since it was not opened overlapped. Windows has no FIFO in a directory. */
geng_cancel geng_os_file_open(void *path, int32_t access, int32_t creation, geng_wait *wait) {
    GENG_OS_WPATH(p, path, wait);
    DWORD rights = access == 0 ? GENERIC_READ : access == 1 ? GENERIC_WRITE : GENERIC_READ | GENERIC_WRITE;
    /* made or emptied: opened, then emptied, as `writeFile` (§OS53) */
    static const DWORD by_creation[] = {OPEN_EXISTING, OPEN_ALWAYS, OPEN_ALWAYS, CREATE_NEW};
    DWORD disposition = access == 0 ? OPEN_EXISTING : by_creation[creation & 3];
    HANDLE f = open_file(p, rights, disposition, 0);
    if (f == INVALID_HANDLE_VALUE) return fail_at(wait, p, 0);
    if (access != 0 && (creation & 3) == 2 && GetFileType(f) == FILE_TYPE_DISK && !SetEndOfFile(f))
        return fail_closing(wait, (int) GetLastError(), f, INVALID_HANDLE_VALUE);
    geng_os_handle *h = geng_os_handle_new(f, 0);
    if (GetFileType(f) != FILE_TYPE_DISK) h->standard = 1;
    h->which = -1;
    return geng_os_succeed(wait, geng_slot_P(h));
}

/* The program's standard input (0), output (1) or error (2), as a handle
 * (D546). Each call answers a new handle on the same system handle. */
geng_cancel geng_os_file_standard(int32_t which, geng_wait *wait) {
    static const DWORD ids[] = {STD_INPUT_HANDLE, STD_OUTPUT_HANDLE, STD_ERROR_HANDLE};
    HANDLE s = GetStdHandle(ids[which < 0 || which > 2 ? 0 : which]);
    geng_os_handle *h = geng_os_handle_new(s == NULL ? INVALID_HANDLE_VALUE : s, 0);
    h->standard = 1;
    h->which = which;
    return geng_os_succeed(wait, geng_slot_P(h));
}

/* The handle is given up whatever CloseHandle says. A read or a write in
 * flight on a pipe is cancelled first, and completes as cancelled. A
 * standard handle's is the parent's and is left open. */
geng_cancel geng_os_file_close(void *handle, geng_wait *wait) {
    geng_os_handle *h = handle;
    HANDLE s = h->handle;
    if (s == NULL) return geng_os_fail(wait, ERROR_INVALID_HANDLE);
    h->handle = NULL;
    h->kept = NULL;
    if (h->standard && h->which >= 0) return geng_os_succeed(wait, geng_slot_U(0));
    if (h->pipe) CancelIoEx(s, NULL);
    /* A connection's is a socket (`geng_os_net.c`), which only closesocket
     * may close. */
    BOOL closed = h->socket ? closesocket((SOCKET) s) == 0 : CloseHandle(s);
    DWORD error = closed ? 0 : h->socket ? (DWORD) WSAGetLastError() : GetLastError();
    /* A terminal's: what is typed, then the console, which hangs it up. */
    if (h->terminal) {
        if (h->input != NULL) {
            CancelIoEx(h->input, NULL);
            CloseHandle(h->input);
            h->input = NULL;
        }
        geng_os_console_close(h);
    }
    if (!closed) return geng_os_fail(wait, (int) error);
    return geng_os_succeed(wait, geng_slot_U(0));
}
