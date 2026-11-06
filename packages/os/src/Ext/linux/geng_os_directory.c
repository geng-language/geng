/* `Os.Directory`'s rows (geng-lang docs/m3-os.md §OS19), in place as
 * `Os.File`'s are (D527), failing with `errno` (`geng_os.h`). */

#define _GNU_SOURCE

#include <dirent.h>
#include <fcntl.h>
#include <ftw.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <unistd.h>

#include "geng_os.h"

/* `Os.File.Kind`'s constructors, in order, as `geng_os_file.c` has them. */
enum { KIND_FILE, KIND_DIRECTORY, KIND_LINK, KIND_OTHER };

geng_cancel geng_os_directory_create(void *path, geng_wait *wait) {
    GENG_OS_CPATH(p, path, wait);
    if (mkdir(p, 0777) < 0) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* Every directory on the way that is not there, and the last. One that is
 * there already is left as it is; a file where a directory should be fails,
 * with `AlreadyExists` when it is the last and `NotADirectory` when it is on
 * the way. */
geng_cancel geng_os_directory_createAll(void *path, geng_wait *wait) {
    GENG_OS_CPATH(p, path, wait);
    size_t n = strlen(p);
    for (size_t k = 1; k < n; k++) {
        if (p[k] != '/' || p[k - 1] == '/') continue;
        p[k] = 0;
        int made = mkdir(p, 0777);
        int code = errno;
        p[k] = '/';
        if (made < 0 && code != EEXIST) return geng_os_fail(wait, code);
    }
    if (mkdir(p, 0777) < 0) {
        int code = errno;
        struct stat st;
        if (code != EEXIST || stat(p, &st) < 0 || !S_ISDIR(st.st_mode)) return geng_os_fail(wait, code);
    }
    return geng_os_succeed(wait, geng_slot_U(0));
}

typedef struct entry {
    char *name;
    size_t length;
    uint8_t kind;
} entry;

/* By bytes, a prefix first: the order `Os.Path` gives one component. */
static int by_name(const void *a, const void *b) {
    const entry *x = a;
    const entry *y = b;
    size_t common = x->length < y->length ? x->length : y->length;
    int c = memcmp(x->name, y->name, common);
    if (c != 0) return c;
    return (x->length > y->length) - (x->length < y->length);
}

static uint8_t kind_of(int dirfd, const struct dirent *d) {
    switch (d->d_type) {
    case DT_REG: return KIND_FILE;
    case DT_DIR: return KIND_DIRECTORY;
    case DT_LNK: return KIND_LINK;
    case DT_UNKNOWN: {
        /* A file system that does not say in the entry, which is allowed. */
        struct stat st;
        if (fstatat(dirfd, d->d_name, &st, AT_SYMLINK_NOFOLLOW) < 0) return KIND_OTHER;
        if (S_ISREG(st.st_mode)) return KIND_FILE;
        if (S_ISDIR(st.st_mode)) return KIND_DIRECTORY;
        if (S_ISLNK(st.st_mode)) return KIND_LINK;
        return KIND_OTHER;
    }
    default: return KIND_OTHER;
    }
}

/* The names in a directory, `.` and `..` left out, in `by_name`'s order, and
 * then one more `Bytes` holding each name's kind as a byte, in the same order:
 * a row cannot build a record (`Os.Internal.Row`). */
geng_cancel geng_os_directory_list(void *path, geng_wait *wait) {
    GENG_OS_CPATH(p, path, wait);
    DIR *dir = opendir(p);
    if (dir == NULL) return geng_os_fail(wait, errno);
    size_t count = 0;
    size_t capacity = 64;
    entry *entries = malloc(capacity * sizeof *entries);
    if (entries == NULL) geng_crash("out of memory listing a directory");
    for (;;) {
        errno = 0;
        struct dirent *d = readdir(dir);
        if (d == NULL) {
            if (errno != 0) {
                int code = errno;
                for (size_t k = 0; k < count; k++) free(entries[k].name);
                free(entries);
                closedir(dir);
                return geng_os_fail(wait, code);
            }
            break;
        }
        if (strcmp(d->d_name, ".") == 0 || strcmp(d->d_name, "..") == 0) continue;
        if (count == capacity) {
            capacity *= 2;
            entries = realloc(entries, capacity * sizeof *entries);
            if (entries == NULL) geng_crash("out of memory listing a directory");
        }
        size_t length = strlen(d->d_name);
        char *name = malloc(length);
        if (name == NULL) geng_crash("out of memory listing a directory");
        memcpy(name, d->d_name, length);
        entries[count++] = (entry) {name, length, kind_of(dirfd(dir), d)};
    }
    closedir(dir);
    qsort(entries, count, sizeof *entries, by_name);
    geng_array *answer = geng_array_alloc((int32_t) count + 1, sizeof(void *), 0);
    void **items = geng_array_items(answer);
    geng_bytes *kinds = geng_os_bytes_alloc(count);
    for (size_t k = 0; k < count; k++) {
        items[k] = geng_os_bytes(entries[k].name, entries[k].length);
        kinds->data[k] = entries[k].kind;
        free(entries[k].name);
    }
    items[count] = kinds;
    free(entries);
    return geng_os_succeed(wait, geng_slot_P(answer));
}

geng_cancel geng_os_directory_remove(void *path, geng_wait *wait) {
    GENG_OS_CPATH(p, path, wait);
    if (rmdir(p) < 0) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* The first failure `removeAll`'s walk met. One thread walks, so a static is
 * enough for nftw(3)'s callback, which has no argument of its own. */
static int remove_failed;

static int remove_one(const char *path, const struct stat *st, int flag, struct FTW *at) {
    (void) st;
    (void) at;
    int r = flag == FTW_DP ? rmdir(path) : flag == FTW_DNR ? (errno = EACCES, -1) : unlink(path);
    if (r < 0) {
        remove_failed = errno;
        return 1;
    }
    return 0;
}

/* What is at `path` and, when it is a directory, everything under it, after
 * it. A link is removed and what it leads to is not (`FTW_PHYS`). The walk
 * stops at the first failure. */
geng_cancel geng_os_directory_removeAll(void *path, geng_wait *wait) {
    GENG_OS_CPATH(p, path, wait);
    remove_failed = 0;
    int r = nftw(p, remove_one, 16, FTW_DEPTH | FTW_PHYS);
    if (r < 0) return geng_os_fail(wait, errno);
    if (r > 0) return geng_os_fail(wait, remove_failed);
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* The directory temporary files go in: `TMPDIR` when it is set and not
 * empty, and `/tmp` otherwise, as Rust's `env::temp_dir` and Python's
 * `tempfile` answer on Linux. */
static const char *temporary(void) {
    const char *dir = getenv("TMPDIR");
    return dir != NULL && dir[0] != 0 ? dir : "/tmp";
}

geng_cancel geng_os_directory_temporary(geng_wait *wait) {
    const char *dir = temporary();
    return geng_os_succeed(wait, geng_slot_P(geng_os_bytes(dir, strlen(dir))));
}

/* A new directory in `temporary()`, named `prefix` and six characters
 * mkdtemp(3) chooses, which only this program can enter. */
geng_cancel geng_os_directory_makeTemporary(void *prefix, geng_wait *wait) {
    GENG_OS_CPATH(name, prefix, wait);
    const char *dir = temporary();
    size_t n = strlen(dir) + 1 + strlen(name) + 6;
    char *template = geng_alloc_atomic(n + 1, GENG_HEADER_RAW(n + 1));
    strcpy(template, dir);
    strcat(template, "/");
    strcat(template, name);
    strcat(template, "XXXXXX");
    if (mkdtemp(template) == NULL) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, geng_slot_P(geng_os_bytes(template, n)));
}
