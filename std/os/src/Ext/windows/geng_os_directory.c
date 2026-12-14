/* `Os.Directory`'s rows on Windows (geng-lang docs/m4-windows.md §WN17), in
 * place as `Os.File`'s are (D527), failing with `GetLastError`'s code, with
 * the portable kind where Windows names it less closely
 * (`geng_os_file_code`). */

#define _CRT_RAND_S
#include <stdlib.h>

#include "geng_os.h"

/* `Os.File.Kind`'s constructors, in order, as `geng_os_file.c` has them. */
enum { KIND_FILE, KIND_DIRECTORY, KIND_LINK, KIND_OTHER };

static geng_cancel fail_at(geng_wait *wait, const wchar_t *path) {
    return geng_os_fail(wait, geng_os_file_code(path, GetLastError()));
}

static int is_separator(wchar_t c) { return c == L'\\' || c == L'/'; }

geng_cancel geng_os_directory_create(void *path, geng_wait *wait) {
    GENG_OS_WPATH(p, path, wait);
    if (!CreateDirectoryW(p, NULL)) return fail_at(wait, p);
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* A new directory inherits its parent's permissions, which under the user's
 * profile are the user's alone: `create`, as Os.Directory.createPrivate says. */
geng_cancel geng_os_directory_createPrivate(void *path, geng_wait *wait) {
    return geng_os_directory_create(path, wait);
}

static int is_directory(const wchar_t *path) {
    DWORD a = GetFileAttributesW(path);
    return a != INVALID_FILE_ATTRIBUTES && (a & FILE_ATTRIBUTE_DIRECTORY);
}

/* The directory and every one on the way that is not there, as Rust's
 * `create_dir_all` makes them: make it, and when what is missing is a
 * directory on the way, make its parent first and try again. So a drive, a
 * share or the root is never made, only found. Answers 0 or the code. */
static DWORD create_all(wchar_t *p) {
    if (CreateDirectoryW(p, NULL)) return 0;
    DWORD e = GetLastError();
    if (e == ERROR_ALREADY_EXISTS) return is_directory(p) ? 0 : e;
    if (e != ERROR_PATH_NOT_FOUND) return e;
    size_t n = wcslen(p);
    while (n > 0 && is_separator(p[n - 1])) n--;
    while (n > 0 && !is_separator(p[n - 1])) n--;
    size_t cut = n;
    while (cut > 0 && is_separator(p[cut - 1])) cut--;
    if (cut == 0 || p[cut - 1] == L':') return e;
    wchar_t saved = p[cut];
    p[cut] = 0;
    DWORD up = create_all(p);
    p[cut] = saved;
    /* A file where a directory on the way should be: `NotADirectory`. */
    if (up == ERROR_ALREADY_EXISTS) return ERROR_DIRECTORY;
    if (up != 0) return up;
    if (CreateDirectoryW(p, NULL)) return 0;
    e = GetLastError();
    return e == ERROR_ALREADY_EXISTS && is_directory(p) ? 0 : e;
}

/* Every directory on the way that is not there, and the last. One that is
 * there already is left as it is; a file where a directory should be fails,
 * with `AlreadyExists` when it is the last and `NotADirectory` when it is on
 * the way. */
geng_cancel geng_os_directory_createAll(void *path, geng_wait *wait) {
    GENG_OS_WPATH(p, path, wait);
    DWORD e = create_all(p);
    if (e != 0) return geng_os_fail(wait, geng_os_file_code(p, e));
    return geng_os_succeed(wait, geng_slot_U(0));
}

typedef struct entry {
    geng_bytes *name;
    uint8_t kind;
} entry;

/* By bytes, a prefix first: the order `Os.Path` gives one component. The
 * names are WTF-8, whose bytes sort as the code points do. */
static int by_name(const void *a, const void *b) {
    const geng_bytes *x = ((const entry *) a)->name;
    const geng_bytes *y = ((const entry *) b)->name;
    size_t common = (size_t) (x->length < y->length ? x->length : y->length);
    int c = memcmp(x->data, y->data, common);
    if (c != 0) return c;
    return (x->length > y->length) - (x->length < y->length);
}

static uint8_t kind_of(const WIN32_FIND_DATAW *d) {
    if ((d->dwFileAttributes & FILE_ATTRIBUTE_REPARSE_POINT) && d->dwReserved0 == IO_REPARSE_TAG_SYMLINK) return KIND_LINK;
    if (d->dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) return KIND_DIRECTORY;
    if (d->dwFileAttributes & FILE_ATTRIBUTE_DEVICE) return KIND_OTHER;
    return KIND_FILE;
}

/* `path` and `\*`, for a search of everything in it. */
static wchar_t *pattern(const wchar_t *p) {
    size_t n = wcslen(p);
    wchar_t *q = geng_alloc_atomic((n + 3) * sizeof *q, GENG_HEADER_RAW((n + 3) * sizeof *q));
    memcpy(q, p, n * sizeof *q);
    if (n > 0 && !is_separator(p[n - 1]) && p[n - 1] != L':') q[n++] = L'\\';
    q[n++] = L'*';
    q[n] = 0;
    return q;
}

static int dots(const wchar_t *name) {
    return (name[0] == L'.' && name[1] == 0) || (name[0] == L'.' && name[1] == L'.' && name[2] == 0);
}

/* The names in a directory, `.` and `..` left out, in `by_name`'s order, and
 * then one more `Bytes` holding each name's kind as a byte, in the same order:
 * a row cannot build a record (`Os.Internal.Row`). The entries are held in an
 * array the collector sees while the search goes on, since a name is a Geng
 * `Bytes` and may move. */
geng_cancel geng_os_directory_list(void *path, geng_wait *wait) {
    GENG_OS_WPATH(p, path, wait);
    DWORD a = GetFileAttributesW(p);
    if (a == INVALID_FILE_ATTRIBUTES) return fail_at(wait, p);
    if (!(a & FILE_ATTRIBUTE_DIRECTORY)) return geng_os_fail(wait, ERROR_DIRECTORY);
    WIN32_FIND_DATAW d;
    HANDLE search = FindFirstFileExW(pattern(p), FindExInfoBasic, &d, FindExSearchNameMatch, NULL, FIND_FIRST_EX_LARGE_FETCH);
    if (search == INVALID_HANDLE_VALUE) {
        if (GetLastError() == ERROR_FILE_NOT_FOUND) {
            geng_array *answer = geng_array_alloc(1, sizeof(void *), 0);
            void *name = geng_os_bytes_alloc(0);
            ((void **) geng_array_items(answer))[0] = name;
            geng_write_barrier(answer, &((void **) geng_array_items(answer))[0], name);
            return geng_os_succeed(wait, geng_slot_P(answer));
        }
        return fail_at(wait, p);
    }
    int32_t count = 0, capacity = 64;
    geng_array *names = geng_array_alloc(capacity, sizeof(void *), 0);
    uint8_t *kinds = malloc((size_t) capacity);
    if (kinds == NULL) geng_crash("out of memory listing a directory");
    do {
        if (dots(d.cFileName)) continue;
        if (count == capacity) {
            capacity *= 2;
            geng_array *bigger = geng_array_alloc(capacity, sizeof(void *), 0);
            memcpy(geng_array_items(bigger), geng_array_items(names), (size_t) count * sizeof(void *));
            names = bigger;
            kinds = realloc(kinds, (size_t) capacity);
            if (kinds == NULL) geng_crash("out of memory listing a directory");
        }
        geng_bytes *name = geng_os_wtf8(d.cFileName, -1);
        void **item = (void **) geng_array_items(names) + count;
        *item = name;
        geng_write_barrier(names, item, name);
        kinds[count++] = kind_of(&d);
    } while (FindNextFileW(search, &d));
    DWORD e = GetLastError();
    FindClose(search);
    if (e != ERROR_NO_MORE_FILES) {
        free(kinds);
        return geng_os_fail(wait, (int) e);
    }
    /* Sorted with nothing allocated, so nothing moves while it is. */
    entry *entries = malloc((size_t) (count > 0 ? count : 1) * sizeof *entries);
    if (entries == NULL) geng_crash("out of memory listing a directory");
    for (int32_t k = 0; k < count; k++) entries[k] = (entry) {((geng_bytes **) geng_array_items(names))[k], kinds[k]};
    qsort(entries, (size_t) count, sizeof *entries, by_name);
    uint8_t *sorted = malloc((size_t) (count > 0 ? count : 1));
    if (sorted == NULL) geng_crash("out of memory listing a directory");
    for (int32_t k = 0; k < count; k++) {
        void **item = (void **) geng_array_items(names) + k;
        *item = entries[k].name;
        geng_write_barrier(names, item, entries[k].name);
        sorted[k] = entries[k].kind;
    }
    free(entries);
    free(kinds);
    geng_array *answer = geng_array_alloc(count + 1, sizeof(void *), 0);
    geng_bytes *kind_bytes = geng_os_bytes(sorted, (size_t) count);
    free(sorted);
    void **items = geng_array_items(answer);
    for (int32_t k = 0; k < count; k++) {
        items[k] = ((void **) geng_array_items(names))[k];
        geng_write_barrier(answer, &items[k], items[k]);
    }
    items[count] = kind_bytes;
    geng_write_barrier(answer, &items[count], kind_bytes);
    return geng_os_succeed(wait, geng_slot_P(answer));
}

geng_cancel geng_os_directory_remove(void *path, geng_wait *wait) {
    GENG_OS_WPATH(p, path, wait);
    if (!RemoveDirectoryW(p)) return fail_at(wait, p);
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* REMOVING A TREE
 *
 * What is at a path and, when it is a directory, everything under it, after
 * it; a link (a symbolic link or a junction) is removed and what it leads to
 * is not. The walk is by handle (Dnene85, the security review's N1, the
 * class of Rust's CVE-2022-21658): the old one opened each child by path
 * after looking at its attributes, so a program that swapped a directory for
 * a junction between the look and the open had the walk go into the
 * junction's target and empty it. Now each child is opened relative to its
 * parent's handle (`NtCreateFile`'s `RootDirectory`), never following a
 * reparse point (`FILE_OPEN_REPARSE_POINT`), whether it is a directory to go
 * into is read from the handle it was opened as, and it is deleted by that
 * handle. A swapped child is opened as the junction it now is and deleted as
 * one. This is the walk Rust's std took for that CVE. */

typedef struct {
    USHORT Length, MaximumLength;
    PWSTR Buffer;
} geng_unicode_string;

typedef struct {
    ULONG Length;
    HANDLE RootDirectory;
    geng_unicode_string *ObjectName;
    ULONG Attributes;
    PVOID SecurityDescriptor, SecurityQualityOfService;
} geng_object_attributes;

typedef struct {
    union {
        LONG Status;
        PVOID Pointer;
    };
    ULONG_PTR Information;
} geng_io_status_block;

typedef LONG(NTAPI *geng_nt_create_file)(PHANDLE, ACCESS_MASK, geng_object_attributes *, geng_io_status_block *,
                                          PLARGE_INTEGER, ULONG, ULONG, ULONG, ULONG, PVOID, ULONG);
typedef ULONG(NTAPI *geng_rtl_nt_status_to_dos_error)(LONG);

#define GENG_FILE_OPEN 0x00000001
#define GENG_FILE_SYNCHRONOUS_IO_NONALERT 0x00000020
#define GENG_FILE_OPEN_REPARSE_POINT 0x00200000
#define GENG_FILE_OPEN_FOR_BACKUP_INTENT 0x00004000
#define GENG_OBJ_CASE_INSENSITIVE 0x00000040

/* ntdll's two functions, looked up once; ntdll is in every process. */
static geng_nt_create_file nt_create_file;
static geng_rtl_nt_status_to_dos_error nt_status_to_dos;

static int ntdll_ready(void) {
    if (nt_create_file == NULL) {
        HMODULE ntdll = GetModuleHandleW(L"ntdll.dll");
        if (ntdll == NULL) return 0;
        nt_status_to_dos = (geng_rtl_nt_status_to_dos_error) (void (*)(void)) GetProcAddress(ntdll, "RtlNtStatusToDosError");
        nt_create_file = (geng_nt_create_file) (void (*)(void)) GetProcAddress(ntdll, "NtCreateFile");
    }
    return nt_create_file != NULL && nt_status_to_dos != NULL;
}

#define TREE_ACCESS (DELETE | SYNCHRONIZE | FILE_LIST_DIRECTORY | FILE_READ_ATTRIBUTES)
#define TREE_SHARE (FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE)

/* A child of the directory `parent`, by its name, as itself: a reparse
 * point is opened, not followed. Answers 0 and the handle, or the code. */
static DWORD open_child(HANDLE parent, const wchar_t *name, ULONG bytes, HANDLE *out) {
    geng_unicode_string u = {(USHORT) bytes, (USHORT) bytes, (PWSTR) name};
    geng_object_attributes oa = {sizeof oa, parent, &u, GENG_OBJ_CASE_INSENSITIVE, NULL, NULL};
    geng_io_status_block io;
    memset(&io, 0, sizeof io);
    LONG status = nt_create_file(out, TREE_ACCESS, &oa, &io, NULL, 0, TREE_SHARE, GENG_FILE_OPEN,
                                 GENG_FILE_SYNCHRONOUS_IO_NONALERT | GENG_FILE_OPEN_REPARSE_POINT |
                                     GENG_FILE_OPEN_FOR_BACKUP_INTENT,
                                 NULL, 0);
    if (status < 0) {
        *out = INVALID_HANDLE_VALUE;
        return nt_status_to_dos(status);
    }
    return 0;
}

/* Whether the opened thing is a directory to go into: a directory that is
 * not a reparse point, read from the handle, not the name. */
static DWORD walkable(HANDLE h, int *dir) {
    FILE_ATTRIBUTE_TAG_INFO tag;
    if (!GetFileInformationByHandleEx(h, FileAttributeTagInfo, &tag, sizeof tag)) return GetLastError();
    *dir = (tag.FileAttributes & FILE_ATTRIBUTE_DIRECTORY) && !(tag.FileAttributes & FILE_ATTRIBUTE_REPARSE_POINT);
    return 0;
}

/* The opened thing deleted by its handle: with POSIX semantics, so its name
 * goes at once, and ignoring the read-only attribute, as unlink ignores a
 * file's mode on Linux; or, where the file system or Windows has no such
 * disposition (FAT, before Windows 10 1607), the plain one. */
static DWORD delete_handle(HANDLE h) {
    FILE_DISPOSITION_INFO_EX ex = {FILE_DISPOSITION_FLAG_DELETE | FILE_DISPOSITION_FLAG_POSIX_SEMANTICS |
                                   FILE_DISPOSITION_FLAG_IGNORE_READONLY_ATTRIBUTE};
    if (SetFileInformationByHandle(h, FileDispositionInfoEx, &ex, sizeof ex)) return 0;
    DWORD e = GetLastError();
    if (e != ERROR_INVALID_PARAMETER && e != ERROR_NOT_SUPPORTED && e != ERROR_INVALID_FUNCTION) return e;
    FILE_DISPOSITION_INFO plain = {TRUE};
    return SetFileInformationByHandle(h, FileDispositionInfo, &plain, sizeof plain) ? 0 : GetLastError();
}

/* Everything in the directory `dir` deleted, each child by a handle opened
 * from `dir`'s; then `dir` itself. Answers 0 or the first failure, where
 * the walk stops. */
static DWORD remove_under(HANDLE dir) {
    /* a listing at a time, read from the handle */
    size_t size = 64 * 1024;
    unsigned char *buffer = malloc(size);
    if (buffer == NULL) return ERROR_NOT_ENOUGH_MEMORY;
    DWORD failed = 0;
    FILE_INFO_BY_HANDLE_CLASS kind = FileIdBothDirectoryRestartInfo;
    for (;;) {
        if (!GetFileInformationByHandleEx(dir, kind, buffer, (DWORD) size)) {
            DWORD e = GetLastError();
            if (e != ERROR_NO_MORE_FILES) failed = e;
            break;
        }
        kind = FileIdBothDirectoryInfo;
        FILE_ID_BOTH_DIR_INFO *entry = (FILE_ID_BOTH_DIR_INFO *) buffer;
        for (;;) {
            ULONG bytes = entry->FileNameLength;
            int dot = (bytes == 2 && entry->FileName[0] == L'.') ||
                      (bytes == 4 && entry->FileName[0] == L'.' && entry->FileName[1] == L'.');
            if (!dot) {
                HANDLE child;
                failed = open_child(dir, entry->FileName, bytes, &child);
                if (failed == 0) {
                    int into = 0;
                    failed = walkable(child, &into);
                    if (failed == 0) failed = into ? remove_under(child) : delete_handle(child);
                    CloseHandle(child);
                }
                if (failed != 0) break;
            }
            if (entry->NextEntryOffset == 0) break;
            entry = (FILE_ID_BOTH_DIR_INFO *) ((unsigned char *) entry + entry->NextEntryOffset);
        }
        if (failed != 0) break;
    }
    free(buffer);
    if (failed != 0) return failed;
    return delete_handle(dir);
}

static DWORD remove_all(const wchar_t *p) {
    if (!ntdll_ready()) return ERROR_PROC_NOT_FOUND;
    HANDLE h = CreateFileW(p, TREE_ACCESS, TREE_SHARE, NULL, OPEN_EXISTING,
                           FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT, NULL);
    if (h == INVALID_HANDLE_VALUE) return GetLastError();
    int into = 0;
    DWORD failed = walkable(h, &into);
    if (failed == 0) failed = into ? remove_under(h) : delete_handle(h);
    CloseHandle(h);
    return failed;
}

geng_cancel geng_os_directory_removeAll(void *path, geng_wait *wait) {
    GENG_OS_WPATH(p, path, wait);
    DWORD e = remove_all(p);
    if (e != 0) return geng_os_fail(wait, geng_os_file_code(p, e));
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* The directory temporary files go in: `GetTempPathW`'s, which reads `TMP`,
 * `TEMP` and `USERPROFILE` in that order, as Rust's `env::temp_dir` answers on
 * Windows, without the separator it ends with unless that is a root's. */
static wchar_t *temporary(void) {
    DWORD size = GetTempPathW(0, NULL);
    wchar_t *dir = geng_alloc_atomic((size + 1) * sizeof *dir, GENG_HEADER_RAW((size + 1) * sizeof *dir));
    DWORD n = size == 0 ? 0 : GetTempPathW(size + 1, dir);
    if (n == 0 || n > size) {
        dir[0] = L'.';
        dir[1] = 0;
        return dir;
    }
    if (n > 1 && is_separator(dir[n - 1]) && dir[n - 2] != L':') dir[n - 1] = 0;
    return dir;
}

geng_cancel geng_os_directory_temporary(geng_wait *wait) {
    return geng_os_succeed(wait, geng_slot_P(geng_os_wtf8(temporary(), -1)));
}

/* A new directory in `temporary()`, named `prefix` and six letters and
 * digits from `rand_s`, tried again with others when one is taken, as
 * mkdtemp(3) does; `rand_s` failing fails it, where every name was the
 * same (m3-os.md §OS47). It has the temporary directory's permissions, which on
 * Windows are its user's. */
geng_cancel geng_os_directory_makeTemporary(void *prefix, geng_wait *wait) {
    GENG_OS_WPATH(name, prefix, wait);
    if (wcspbrk(name, L"\\/:") != NULL) return geng_os_fail(wait, GENG_OS_SEPARATOR);
    static const wchar_t letters[] = L"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";
    wchar_t *dir = temporary();
    size_t d = wcslen(dir), m = wcslen(name);
    wchar_t *made = geng_alloc_atomic((d + m + 8) * sizeof *made, GENG_HEADER_RAW((d + m + 8) * sizeof *made));
    memcpy(made, dir, d * sizeof *made);
    made[d] = L'\\';
    memcpy(made + d + 1, name, m * sizeof *made);
    wchar_t *tail = made + d + 1 + m;
    for (int tries = 0; tries < 100; tries++) {
        for (int k = 0; k < 6; k++) {
            unsigned int r = 0;
            if (rand_s(&r) != 0) return geng_os_fail(wait, GENG_OS_NO_RANDOM);
            tail[k] = letters[r % 62];
        }
        tail[6] = 0;
        if (CreateDirectoryW(made, NULL)) return geng_os_succeed(wait, geng_slot_P(geng_os_wtf8(made, -1)));
        if (GetLastError() != ERROR_ALREADY_EXISTS) return fail_at(wait, made);
    }
    return geng_os_fail(wait, ERROR_ALREADY_EXISTS);
}

/* WATCHING (geng-lang docs/m4-puritty.md §VA64, Dnene39)
 *
 * A watcher is a handle on the directory, opened for overlapped I/O and
 * bound to the loop's completion port, with one `ReadDirectoryChangesW`
 * outstanding at a time: the system completes it when something changes,
 * with the changes in its buffer, and `watch_done` emits them and starts the
 * next. Each change is a message, `Bytes` of its kind (`Os.Directory`'s
 * `changeOf` order) and then the entry's name as WTF-8, made into the
 * program's message by `build` and emitted into `source`.
 *
 * A read that completes with nothing in it, or `ERROR_NOTIFY_ENUM_DIR`, is
 * the system's buffer overflowing: `Lost`. Any other failure, completing or
 * starting the next read, is the directory gone (removed, which the handle's
 * `FILE_SHARE_DELETE` allows, or its volume): `Gone`, and the watcher stops.
 * A watcher whose source is closed, that was stopped, or that is gone closes
 * its handle, once its read has completed: `unwatch` cancels the read and
 * `watch_done` closes the handle when the system hands it back. */

enum { CHANGE_ADDED, CHANGE_REMOVED, CHANGED, CHANGE_LOST, CHANGE_GONE };

#define WATCH_BUFFER 65536
#define WATCH_FILTER                                                                                         \
    (FILE_NOTIFY_CHANGE_FILE_NAME | FILE_NOTIFY_CHANGE_DIR_NAME | FILE_NOTIFY_CHANGE_ATTRIBUTES |            \
     FILE_NOTIFY_CHANGE_SIZE | FILE_NOTIFY_CHANGE_LAST_WRITE | FILE_NOTIFY_CHANGE_CREATION)

typedef struct watcher {
    void *source;
    void *build;
    void *adapter;
    HANDLE handle;
    geng_overlapped *op;
    int32_t stopped;
    int32_t pad;
} watcher;

#define WATCHER_HEADER                                                                                       \
    (GENG_HEADER_WORDS(watcher) | GENG_HEADER_POINTER(watcher, source) | GENG_HEADER_POINTER(watcher, build))

static void watch_done(void *env, uint8_t *buffer, uint32_t bytes, uint32_t error);

/* Closes the handle, once no read is outstanding. */
static void watch_close(watcher *w) {
    w->stopped = 1;
    if (w->op == NULL && w->handle != NULL) {
        CloseHandle(w->handle);
        w->handle = NULL;
    }
}

/* Emits one change; answers 0 once the watcher has stopped. */
static int emit(watcher *w, int kind, const wchar_t *name, ptrdiff_t units) {
    geng_bytes *n = units > 0 ? geng_os_wtf8(name, units) : NULL;
    size_t length = n != NULL ? (size_t) n->length : 0;
    geng_bytes *b = geng_os_bytes_alloc(length + 1);
    b->data[0] = (uint8_t) kind;
    if (length > 0) memcpy(b->data + 1, n->data, length);
    geng_slot msg = geng_call(w->build, w->adapter, (geng_slot[]) {geng_slot_P(b)});
    if (!geng_source_emit(w->source, msg)) w->stopped = 1;
    return !w->stopped;
}

/* Starts the next read; answers 0, or the system's error with none started. */
static int watch_arm(watcher *w) {
    geng_overlapped *o = geng_overlapped_new(WATCH_BUFFER, watch_done, w);
    if (!ReadDirectoryChangesW(w->handle, geng_overlapped_buffer(o), WATCH_BUFFER, FALSE, WATCH_FILTER, NULL,
                               geng_overlapped_os(o), NULL)) {
        DWORD error = GetLastError();
        if (error != ERROR_IO_PENDING) {
            geng_overlapped_drop(o);
            return (int) error;
        }
    }
    w->op = o;
    return 0;
}

static void watch_done(void *env, uint8_t *buffer, uint32_t bytes, uint32_t error) {
    watcher *w = env;
    w->op = NULL;
    if (w->stopped || error == ERROR_OPERATION_ABORTED) {
        watch_close(w);
        return;
    }
    if (error == ERROR_NOTIFY_ENUM_DIR || (error == 0 && bytes == 0)) {
        if (!emit(w, CHANGE_LOST, NULL, 0)) {
            watch_close(w);
            return;
        }
    } else if (error != 0) {
        emit(w, CHANGE_GONE, NULL, 0);
        watch_close(w);
        return;
    } else {
        for (uint8_t *at = buffer; at + offsetof(FILE_NOTIFY_INFORMATION, FileName) <= buffer + bytes;) {
            /* the entry's fields read by copy: Wine does not round an
             * entry's offset up to four bytes as Windows does (§VA64) */
            FILE_NOTIFY_INFORMATION f;
            memcpy(&f, at, offsetof(FILE_NOTIFY_INFORMATION, FileName));
            int kind = -1;
            switch (f.Action) {
            case FILE_ACTION_ADDED:
            case FILE_ACTION_RENAMED_NEW_NAME: kind = CHANGE_ADDED; break;
            case FILE_ACTION_REMOVED:
            case FILE_ACTION_RENAMED_OLD_NAME: kind = CHANGE_REMOVED; break;
            case FILE_ACTION_MODIFIED: kind = CHANGED; break;
            }
            if (kind >= 0) {
                size_t units = f.FileNameLength / sizeof(wchar_t);
                wchar_t *name = malloc((units + 1) * sizeof *name);
                if (name == NULL) geng_crash("Os.Directory.watch: out of memory for a name");
                memcpy(name, at + offsetof(FILE_NOTIFY_INFORMATION, FileName), units * sizeof *name);
                int going = emit(w, kind, name, (ptrdiff_t) units);
                free(name);
                if (!going) {
                    watch_close(w);
                    return;
                }
            }
            if (f.NextEntryOffset == 0) break;
            at += f.NextEntryOffset;
        }
    }
    if (watch_arm(w) != 0) {
        emit(w, CHANGE_GONE, NULL, 0);
        watch_close(w);
    }
}

geng_cancel geng_os_directory_watch(void *path, void *source, void *build, void *adapter, geng_wait *wait) {
    GENG_OS_WPATH(p, path, wait);
    DWORD a = GetFileAttributesW(p);
    if (a == INVALID_FILE_ATTRIBUTES) return fail_at(wait, p);
    if (!(a & FILE_ATTRIBUTE_DIRECTORY)) return geng_os_fail(wait, ERROR_DIRECTORY);
    HANDLE h = CreateFileW(p, FILE_LIST_DIRECTORY, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL,
                           OPEN_EXISTING,
                           FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OVERLAPPED | SECURITY_SQOS_PRESENT | SECURITY_IDENTIFICATION,
                           NULL);
    if (h == INVALID_HANDLE_VALUE) return fail_at(wait, p);
    if (!geng_overlapped_bind(h)) {
        DWORD error = GetLastError();
        CloseHandle(h);
        return geng_os_fail(wait, (int) error);
    }
    /* in the old generation, which does not move: `watch_done` holds it
     * across the allocations its messages make */
    watcher *w = geng_alloc_old(sizeof *w, WATCHER_HEADER);
    w->source = source;
    geng_write_barrier(w, &w->source, source);
    w->build = build;
    geng_write_barrier(w, &w->build, build);
    w->adapter = adapter;
    w->handle = h;
    w->op = NULL;
    w->stopped = 0;
    w->pad = 0;
    int error = watch_arm(w);
    if (error != 0) {
        w->stopped = 1;
        CloseHandle(h);
        w->handle = NULL;
        return geng_os_fail(wait, error);
    }
    return geng_os_succeed(wait, geng_slot_P(w));
}

geng_cancel geng_os_directory_unwatch(void *handle, geng_wait *wait) {
    watcher *w = handle;
    if (!w->stopped) {
        w->stopped = 1;
        if (w->op != NULL) CancelIoEx(w->handle, geng_overlapped_os(w->op));
        else watch_close(w);
    }
    return geng_os_succeed(wait, geng_slot_U(0));
}
