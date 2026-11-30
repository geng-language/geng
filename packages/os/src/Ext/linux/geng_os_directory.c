/* `Os.Directory`'s rows (geng-lang docs/m3-os.md §OS19), in place as
 * `Os.File`'s are (D527), failing with `errno` (`geng_os.h`). */

#define _GNU_SOURCE

#include <dirent.h>
#include <fcntl.h>
#include <string.h>
#include <poll.h>
#include <stdlib.h>
#include <sys/inotify.h>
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

/* `create` with mode 0700: mkdir's mode is masked by the umask, which can
 * only take permissions away, so 0700 is what the directory gets or less. */
geng_cancel geng_os_directory_createPrivate(void *path, geng_wait *wait) {
    GENG_OS_CPATH(p, path, wait);
    if (mkdir(p, 0700) < 0) return geng_os_fail(wait, errno);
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
        geng_write_barrier(answer, &items[k], items[k]);
        kinds->data[k] = entries[k].kind;
        free(entries[k].name);
    }
    items[count] = kinds;
    geng_write_barrier(answer, &items[count], kinds);
    free(entries);
    return geng_os_succeed(wait, geng_slot_P(answer));
}

geng_cancel geng_os_directory_remove(void *path, geng_wait *wait) {
    GENG_OS_CPATH(p, path, wait);
    if (rmdir(p) < 0) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, geng_slot_U(0));
}

static int remove_at(int parent, const char *name);

/* Everything in the directory open as `dir`, which is closed here, each entry
 * removed relative to it: 0, or the first failure's errno. */
static int remove_inside(int dir) {
    DIR *d = fdopendir(dir);
    if (d == NULL) {
        int code = errno;
        close(dir);
        return code;
    }
    int failed = 0;
    for (;;) {
        errno = 0;
        struct dirent *e = readdir(d);
        if (e == NULL) {
            failed = errno;
            break;
        }
        if (strcmp(e->d_name, ".") == 0 || strcmp(e->d_name, "..") == 0) continue;
        failed = remove_at(dirfd(d), e->d_name);
        if (failed != 0) break;
    }
    closedir(d);
    return failed;
}

/* `name` in the directory `parent` (or AT_FDCWD) removed, and when it is a
 * directory, what is in it first. A directory is opened from its parent's
 * descriptor with O_NOFOLLOW, and every removal is relative to the
 * descriptor of the directory it is in, so nothing is ever reached by a path
 * that a link put in place meanwhile could lead out of the tree: a directory
 * swapped for a link between the look and the open is refused (ELOOP), where
 * nftw(3) followed it and removed what the link led to (a security review's
 * N1; Rust's CVE-2022-21658). A link is removed, and what it leads to is not. */
static int remove_at(int parent, const char *name) {
    if (unlinkat(parent, name, 0) == 0) return 0;
    /* a directory: Linux says EISDIR, and EPERM is POSIX's word for it */
    if (errno != EISDIR && errno != EPERM) return errno;
    int dir = openat(parent, name, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
    if (dir < 0) return errno;
    int failed = remove_inside(dir);
    if (failed != 0) return failed;
    if (unlinkat(parent, name, AT_REMOVEDIR) < 0) return errno;
    return 0;
}

/* What is at `path` and, when it is a directory, everything under it, after
 * it. The walk stops at the first failure. */
geng_cancel geng_os_directory_removeAll(void *path, geng_wait *wait) {
    GENG_OS_CPATH(p, path, wait);
    int failed = remove_at(AT_FDCWD, p);
    if (failed != 0) return geng_os_fail(wait, failed);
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
    if (strchr(name, '/') != NULL) return geng_os_fail(wait, GENG_OS_SEPARATOR);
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

/* WATCHING (geng-lang docs/m4-puritty.md §VA64, Dnene39)
 *
 * A watcher is one inotify descriptor on one directory, which the
 * scheduler's poll waits on while the watcher runs. Each event becomes a
 * message, `Bytes` of the change's kind (`Os.Directory.changeOf`'s order)
 * and then the entry's name, made into the program's message by `build`
 * and emitted into `source`. A watcher whose source is closed, that was
 * stopped, or whose directory is gone closes its descriptor. */

enum { CHANGE_ADDED, CHANGE_REMOVED, CHANGED, CHANGE_LOST, CHANGE_GONE };

typedef struct watcher {
    void *source;
    void *build;
    void *adapter;
    geng_io *io;
    int32_t fd;
    int32_t stopped;
} watcher;

#define WATCHER_HEADER                                                                             \
    (GENG_HEADER_WORDS(watcher) | GENG_HEADER_POINTER(watcher, source) |                            \
     GENG_HEADER_POINTER(watcher, build) | GENG_HEADER_POINTER(watcher, io))

static void watch_ready(void *env, short revents);

static void watch_stop(watcher *w) {
    if (w->stopped) return;
    w->stopped = 1;
    if (w->io != NULL) geng_io_cancel(w->io);
    w->io = NULL;
    close(w->fd);
    w->fd = -1;
}

/* Emits one change; answers 0 once the watcher has stopped. */
static int emit(watcher *w, int kind, const char *name, size_t n) {
    geng_bytes *b = geng_os_bytes_alloc(n + 1);
    b->data[0] = (uint8_t) kind;
    if (n > 0) memcpy(b->data + 1, name, n);
    geng_slot msg = geng_call(w->build, w->adapter, (geng_slot[]) {geng_slot_P(b)});
    if (!geng_source_emit(w->source, msg)) watch_stop(w);
    return !w->stopped;
}

static void watch_arm(watcher *w) {
    w->io = geng_io_wait(w->fd, POLLIN, watch_ready, w);
    geng_write_barrier(w, &w->io, w->io);
}

static void watch_ready(void *env, short revents) {
    (void) revents;
    watcher *w = env;
    w->io = NULL;
    if (w->stopped) return;
    char buffer[16384] __attribute__((aligned(__alignof__(struct inotify_event))));
    for (;;) {
        ssize_t got = read(w->fd, buffer, sizeof buffer);
        if (got < 0 && errno == EINTR) continue;
        if (got <= 0) break;
        for (char *at = buffer; at < buffer + got;) {
            struct inotify_event *e = (struct inotify_event *) at;
            at += sizeof *e + e->len;
            size_t n = e->len > 0 ? strnlen(e->name, e->len) : 0;
            int kind = -1;
            if (e->mask & IN_Q_OVERFLOW) kind = CHANGE_LOST;
            else if (e->mask & (IN_DELETE_SELF | IN_MOVE_SELF | IN_UNMOUNT | IN_IGNORED)) kind = CHANGE_GONE;
            else if (e->mask & (IN_CREATE | IN_MOVED_TO)) kind = CHANGE_ADDED;
            else if (e->mask & (IN_DELETE | IN_MOVED_FROM)) kind = CHANGE_REMOVED;
            else if (e->mask & (IN_MODIFY | IN_ATTRIB | IN_CLOSE_WRITE)) kind = CHANGED;
            if (kind < 0) continue;
            if (kind == CHANGE_LOST || kind == CHANGE_GONE) n = 0;
            if (!emit(w, kind, e->name, n)) return;
            if (kind == CHANGE_GONE) {
                watch_stop(w);
                return;
            }
        }
    }
    watch_arm(w);
}

geng_cancel geng_os_directory_watch(void *path, void *source, void *build, void *adapter, geng_wait *wait) {
    GENG_OS_CPATH(p, path, wait);
    int fd = inotify_init1(IN_NONBLOCK | IN_CLOEXEC);
    if (fd < 0) return geng_os_fail(wait, errno);
    uint32_t mask = IN_CREATE | IN_DELETE | IN_MOVED_FROM | IN_MOVED_TO | IN_MODIFY | IN_ATTRIB | IN_CLOSE_WRITE |
                    IN_DELETE_SELF | IN_MOVE_SELF | IN_ONLYDIR;
    if (inotify_add_watch(fd, p, mask) < 0) {
        int error = errno;
        close(fd);
        return geng_os_fail(wait, error);
    }
    /* in the old generation, which does not move: `watch_ready` holds it
     * across the allocations its messages make */
    watcher *w = geng_alloc_old(sizeof *w, WATCHER_HEADER);
    w->source = source;
    geng_write_barrier(w, &w->source, source);
    w->build = build;
    geng_write_barrier(w, &w->build, build);
    w->adapter = adapter;
    w->io = NULL;
    w->fd = fd;
    w->stopped = 0;
    watch_arm(w);
    return geng_os_succeed(wait, geng_slot_P(w));
}

geng_cancel geng_os_directory_unwatch(void *handle, geng_wait *wait) {
    watch_stop(handle);
    return geng_os_succeed(wait, geng_slot_U(0));
}

