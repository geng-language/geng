/* `Os.Process`'s rows (geng-lang docs/m3-os.md §OS20): D193's convention in C.
 *
 * A child starts with `pidfd_spawn` (D531: `posix_spawn`, which copies no page
 * tables and runs nothing between `fork` and `exec`), which also answers a
 * pidfd, so the child is named by a descriptor and never by a number the
 * kernel could give to another process once it is reaped. Its exit is a wait
 * on the pidfd in the scheduler's `poll` (D527), and `waitid(P_PIDFD)` reaps
 * it. A glibc older than 2.39 has no `pidfd_spawn`, and there the child starts
 * with `posix_spawn` and its pidfd is `pidfd_open`'s, which is safe because
 * nothing else reaps it.
 *
 * A kernel older than 5.3 has no `pidfd_open` (RHEL8's 4.18, puritty
 * docs/rhel8-etx.md RE3; m3-os.md §OS36). There the first spawn's
 * `pidfd_open` answers `ENOSYS` and every child from then on is named by its
 * pid, which is as safe while only this program reaps it: the kernel gives
 * the number to no other process until it is reaped, and `waitpid` and
 * `kill` on it are made only before that. Its exit is learned from
 * `SIGCHLD`, whose handler writes to a pipe the scheduler's `poll` waits on;
 * each time the pipe is read, every such child is asked with `waitpid`
 * (`WNOHANG`), since signals of one kind merge while pending. Those
 * children are listed from a static, so they are allocated in the old
 * generation. Only the program's thread takes the signal (D895).
 *
 * A glibc older than 2.29 has no `posix_spawn_file_actions_addfchdir_np`;
 * there the parent changes its own directory for the moment of the spawn and
 * changes it back, which the child copies. A thread of the program's that
 * opened a relative path in that moment would see the other directory.
 *
 * Every child is reaped when it exits, waited for or not, as node reaps every
 * child (D774): the spawn leaves a quiet wait on its pidfd, which the stall
 * rule does not count, so a child nobody waits for neither keeps its
 * process-table entry and its pidfd nor keeps a program that waits on nothing
 * else from being told it has stalled. Its code is kept, and `waitForExit`
 * parks on the child and makes the wait count while it does. The pidfd is
 * closed only at the reap, which is also where its one wait is cancelled, so
 * no wait is ever left on a descriptor number the program may be given again.
 *
 * The program is looked up as execvp(3) looks it up, before the spawn and in
 * the parent, in the `PATH` the options give the child, or else the
 * program's own. A working directory is opened before the spawn, so a failure
 * about it is told apart from one about the program: its code has
 * `GENG_OS_SECOND` added.
 *
 * A pipe's own end is non-blocking and, like every descriptor `os` opens,
 * closed on exec, so a second child does not hold the first one's pipes open.
 * A child gets descriptors 0, 1 and 2 and no others, whoever opened them: a
 * library's opened without close-on-exec (FreeType's font files, by
 * `fopen`) was every child's too, and so its children's (puritty's shell
 * held its font files, m3-os.md §OS37). With glibc 2.34 the spawn closes
 * the rest itself (`addclosefrom_np`); before it the parent marks every
 * descriptor from 3 close-on-exec just before the spawn, which a thread of
 * the program's opening one in that moment could still leak.
 * The child's signal mask is emptied, and every signal set back to its
 * default: one the program ignores, as `nohup` or a launcher leaves
 * `SIGHUP`, `SIGINT` or `SIGQUIT`, was the child's too, so a tab's
 * programs outlived its hang-up (m3-os.md §OS50).
 *
 * A child on a terminal (`m3-os.md` §OS25, D1024) starts in a session of its
 * own (`POSIX_SPAWN_SETSID`) and opens the pty's slave by its name as its
 * descriptor 0, without `O_NOCTTY`, which makes it the session's controlling
 * terminal; only an open made after `setsid` does, and `posix_spawn` has no
 * action for `TIOCSCTTY`. The parent holds only the master, whose size and
 * `IUTF8` are set before the spawn, so that its read answers the end once
 * the session has closed every slave. */

#define _GNU_SOURCE

#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <termios.h>
#include <unistd.h>

#include "geng_os.h"

#ifndef P_PIDFD
#define P_PIDFD 3
#endif

#if defined(__GLIBC__) && (__GLIBC__ > 2 || (__GLIBC__ == 2 && __GLIBC_MINOR__ >= 39)) && !defined(GENG_OS_NO_PIDFD_SPAWN)
#define HAVE_PIDFD_SPAWN 1
#endif

#if (!defined(__GLIBC__) || __GLIBC__ > 2 || (__GLIBC__ == 2 && __GLIBC_MINOR__ >= 29)) && !defined(GENG_OS_NO_ADDFCHDIR)
#define HAVE_ADDFCHDIR 1
#endif

#if defined(__GLIBC__) && (__GLIBC__ > 2 || (__GLIBC__ == 2 && __GLIBC_MINOR__ >= 34)) && !defined(GENG_OS_NO_ADDCLOSEFROM)
#define HAVE_ADDCLOSEFROM 1
#else
#include <dirent.h>
/* Every descriptor from 3 marked close-on-exec, for a glibc whose spawn
 * cannot close them: those `/proc/self/fd` lists, or, without it, every
 * number up to the limit. */
static void closed_on_exec_from(int first) {
    DIR *d = opendir("/proc/self/fd");
    if (d != NULL) {
        int own = dirfd(d);
        struct dirent *e;
        while ((e = readdir(d)) != NULL) {
            int fd = atoi(e->d_name);
            if (fd >= first && fd != own) {
                int flags = fcntl(fd, F_GETFD);
                if (flags >= 0 && !(flags & FD_CLOEXEC)) fcntl(fd, F_SETFD, flags | FD_CLOEXEC);
            }
        }
        closedir(d);
        return;
    }
    long most = sysconf(_SC_OPEN_MAX);
    for (int fd = first; fd < (most > 0 && most < 65536 ? most : 65536); fd++) {
        int flags = fcntl(fd, F_GETFD);
        if (flags >= 0 && !(flags & FD_CLOEXEC)) fcntl(fd, F_SETFD, flags | FD_CLOEXEC);
    }
}
#endif

/* The system call numbers a C library older than the calls may not name
 * (x86-64 and AArch64 share them). */
#ifndef SYS_pidfd_open
#define SYS_pidfd_open 434
#endif
#ifndef SYS_pidfd_send_signal
#define SYS_pidfd_send_signal 424
#endif

extern char **environ;

/* `Os.Process.Connection`'s constructors, and `run`'s own: standard input
 * from `/dev/null` and the two outputs piped; `TERMINAL` is `Terminal`. */
enum { INTEGRATED, EXTERNAL, IGNORED, CAPTURED, TERMINAL };

/* A parked `waitForExit`, in its child's list. */
typedef struct exit_wait {
    struct geng_os_child *child;
    geng_wait *wait;
    struct exit_wait *next;
} exit_wait;

#define EXIT_WAIT_HEADER                                                                                      \
    (GENG_HEADER_WORDS(exit_wait) | GENG_HEADER_POINTER(exit_wait, child) | GENG_HEADER_POINTER(exit_wait, wait) | \
     GENG_HEADER_POINTER(exit_wait, next))

/* How a child ended, as `geng_os_process_ending` answers it beside the
 * number `waitForExit` gets (Dnene138): its status, the signal that ended
 * it, or neither, when the kernel reaped it and nothing could say. Windows
 * adds `ENDED_BY_KILL`, and `Os.Process.ending` reads all four. */
enum { ENDED_EXITED, ENDED_SIGNALED, ENDED_UNKNOWN };

/* A child: its pidfd and the quiet wait on it until it is reaped, and then
 * how it ended, `kind` saying whether `code` is a status or a signal; and
 * the `waitForExit`s
 * parked on it. Without pidfds (`by_pid`), its pid instead, no wait of its
 * own, and the next such child not yet reaped. Its header names its
 * pointers, and each is written through the write barrier (D565). */
typedef struct geng_os_child {
    int pidfd;
    int exited;
    int32_t code;
    int32_t pid;
    int32_t kind;
    geng_io *watch;
    exit_wait *waiters;
    struct geng_os_child *next;
} geng_os_child;

#define CHILD_HEADER                                                                                          \
    (GENG_HEADER_WORDS(geng_os_child) | GENG_HEADER_POINTER(geng_os_child, watch) |                          \
     GENG_HEADER_POINTER(geng_os_child, waiters) | GENG_HEADER_POINTER(geng_os_child, next))

/* Whether the kernel has no `pidfd_open`, once a spawn has found it so; the
 * children named by pid and not yet reaped; the pipe `SIGCHLD` writes to,
 * and the wait on it. */
#ifdef GENG_OS_NO_PIDFD_OPEN
static int by_pid = 1; /* as on a kernel before 5.3, for the gates */
#else
static int by_pid;
#endif
static geng_os_child *pid_children;

/* Whether `waitid(P_PIDFD)` is missing, as on Linux 5.3, which has
 * `pidfd_open` and `pidfd_spawn`'s `clone3` but answers `EINVAL` to it
 * (5.4 added it): a child with a pidfd is then still woken by the pidfd's
 * `poll`, and reaped by `waitpid` on its pid (m3-os.md §OS49). */
#ifdef GENG_OS_NO_WAITID_PIDFD
static int no_waitid_pidfd = 1; /* as on a 5.3 kernel, for the gates */
#else
static int no_waitid_pidfd;
#endif

/* The pid a pidfd names, from `/proc/self/fdinfo`, or -1. */
static int32_t pid_of_pidfd(int pidfd) {
    char path[64];
    snprintf(path, sizeof path, "/proc/self/fdinfo/%d", pidfd);
    FILE *f = fopen(path, "re");
    if (f == NULL) return -1;
    char line[128];
    int32_t pid = -1;
    while (fgets(line, sizeof line, f) != NULL)
        if (strncmp(line, "Pid:", 4) == 0) {
            pid = (int32_t) strtol(line + 4, NULL, 10);
            break;
        }
    fclose(f);
    return pid;
}
static int sigchld_pipe[2] = {-1, -1};
static geng_io *sigchld_watch;

static void watch(geng_os_child *child);
static int sigchld_ready(void);
static void sigchld_rearm(void);
static int reap_pid(geng_os_child *child);

/* ARRAYS OF BYTES */

static char *c_string(geng_bytes *b) {
    char *s = geng_alloc_atomic((size_t) b->length + 1, GENG_HEADER_RAW((size_t) b->length + 1));
    if (b->length > 0) memcpy(s, b->data, (size_t) b->length);
    s[b->length] = 0;
    return s;
}

static int holds_nul(geng_bytes *b) { return b->length > 0 && memchr(b->data, 0, (size_t) b->length) != NULL; }

/* The name part of an `environ` entry, up to its first `=` after the first
 * byte, as `Os.Env` splits one. */
static size_t name_length(const char *entry) {
    const char *equals = entry[0] == 0 ? NULL : strchr(entry + 1, '=');
    return equals == NULL ? strlen(entry) : (size_t) (equals - entry);
}

static int given_has(geng_bytes **names, int32_t count, const char *entry) {
    size_t n = name_length(entry);
    for (int32_t k = 0; k < count; k++)
        if ((size_t) names[k]->length == n && memcmp(names[k]->data, entry, n) == 0) return 1;
    return 0;
}

/* The child's environment. `mode` is `EnvironmentVariables`'s constructor: 0
 * the program's own, 1 the program's with the given ones added or replacing,
 * 2 only the given ones. NULL when a name or a value holds a NUL or a name an
 * `=`. */
static char **environment(int32_t mode, geng_array *names_array, geng_array *values_array) {
    if (mode == 0) return environ;
    int32_t count = geng_array_length(names_array);
    geng_bytes **names = geng_array_items(names_array);
    geng_bytes **values = geng_array_items(values_array);
    int32_t kept = 0;
    if (mode == 1)
        for (char **e = environ; *e != NULL; e++) kept++;
    /* An array of pointers, of which posix_spawn is handed the items (D565).
     * One of 4,093 or more is old from the start, and the entries made below
     * are young, so each store is followed by the barrier, or a minor
     * collection between two of them frees what it does not know the array
     * holds (a security review's N2, review-2026-11-21 N1's kind). */
    geng_array *env_array = geng_array_alloc(kept + count + 1, sizeof(char *), 0);
    char **env = geng_array_items(env_array);
    int32_t at = 0;
    if (mode == 1)
        for (char **e = environ; *e != NULL; e++)
            if (!given_has(names, count, *e)) env[at++] = *e;
    for (int32_t k = 0; k < count; k++) {
        geng_bytes *name = names[k], *value = values[k];
        if (name->length == 0 || holds_nul(name) || memchr(name->data + 1, '=', (size_t) name->length - 1) != NULL ||
            holds_nul(value))
            return NULL;
        char *entry = geng_alloc_atomic((size_t) name->length + (size_t) value->length + 2, GENG_HEADER_RAW((size_t) name->length + (size_t) value->length + 2));
        memcpy(entry, name->data, (size_t) name->length);
        entry[name->length] = '=';
        if (value->length > 0) memcpy(entry + name->length + 1, value->data, (size_t) value->length);
        entry[name->length + 1 + value->length] = 0;
        env[at] = entry;
        geng_write_barrier(env_array, &env[at], entry);
        at++;
    }
    env[at] = NULL;
    return env;
}

/* LOOKING A PROGRAM UP */

/* The `PATH` the program is looked up in: the child's when the options gave
 * one, as Rust's `Command` looks it up, or else the program's own, or else
 * execvp(3)'s default. */
static const char *search_path(int32_t mode, char **env) {
    if (mode != 0)
        for (char **e = env; *e != NULL; e++)
            if (strncmp(*e, "PATH=", 5) == 0) return *e + 5;
    const char *own = getenv("PATH");
    return own != NULL ? own : "/bin:/usr/bin";
}

/* The file `program` names: itself when it holds a `/`, and otherwise the
 * first regular file that can be executed in a directory of `path`, an empty
 * entry being the working directory, as execvp(3) has it. Sets `*code` and
 * answers NULL when there is none: `EACCES` when one was found that cannot be
 * executed, `ENOENT` otherwise. */
static char *look_up(const char *program, const char *path, int *code) {
    if (program[0] == 0) {
        *code = ENOENT;
        return NULL;
    }
    if (strchr(program, '/') != NULL) return (char *) program;
    size_t n = strlen(program);
    int denied = 0;
    for (const char *dir = path;; dir++) {
        const char *end = strchrnul(dir, ':');
        size_t d = (size_t) (end - dir);
        char *candidate = geng_alloc_atomic(d + n + 2, GENG_HEADER_RAW(d + n + 2));
        if (d == 0) {
            memcpy(candidate, program, n + 1);
        } else {
            memcpy(candidate, dir, d);
            candidate[d] = '/';
            memcpy(candidate + d + 1, program, n + 1);
        }
        struct stat st;
        if (stat(candidate, &st) == 0 && S_ISREG(st.st_mode)) {
            if (access(candidate, X_OK) == 0) return candidate;
            denied = 1;
        }
        if (*end == 0) break;
        dir = end;
    }
    *code = denied ? EACCES : ENOENT;
    return NULL;
}

/* SPAWN */

static void close_all(int *fds, int count) {
    for (int k = 0; k < count; k++)
        if (fds[k] >= 0) close(fds[k]);
}

/* A new pty's master, `columns` by `rows` (`width` by `height` pixels, 0
 * unknown), `IUTF8` set or cleared, and its slave's name in `slave`; -1 with
 * `errno` set when it cannot be made. */
static int open_master(int32_t columns, int32_t rows, int32_t width, int32_t height, int32_t utf8, char *slave,
                       size_t size) {
    int master = posix_openpt(O_RDWR | O_NOCTTY | O_CLOEXEC);
    if (master < 0) return -1;
    struct termios modes;
    struct winsize window = {.ws_row = (unsigned short) rows,
                             .ws_col = (unsigned short) columns,
                             .ws_xpixel = (unsigned short) width,
                             .ws_ypixel = (unsigned short) height};
    int code = 0;
    if (grantpt(master) < 0 || unlockpt(master) < 0 || tcgetattr(master, &modes) < 0) code = errno;
    if (code == 0) code = ptsname_r(master, slave, size);
    if (code == 0) {
        if (utf8) modes.c_iflag |= IUTF8;
        else modes.c_iflag &= ~(tcflag_t) IUTF8;
        if (tcsetattr(master, TCSANOW, &modes) < 0 || ioctl(master, TIOCSWINSZ, &window) < 0) code = errno;
    }
    if (code != 0) {
        close(master);
        errno = code;
        return -1;
    }
    return master;
}

/* Start `program` with `args`, and answer an array: the child, and for
 * `EXTERNAL` and `CAPTURED` the handles of its standard input (none for
 * `CAPTURED`), output and error, and for `TERMINAL` the master's. `cwd` is
 * the working directory's bytes when `has_cwd` is 1. `mode`, `names` and
 * `values` are `environment`'s. `columns`, `rows`, `width`, `height` and
 * `utf8` are a terminal's, its size already held to 1 to 32,767 and its
 * pixels to 0 to 65,535 by `Os.Process`. */
geng_cancel geng_os_process_spawn(void *program, void *args, int32_t has_cwd, void *cwd, int32_t mode, void *names,
                                  void *values, int32_t connection, int32_t columns, int32_t rows, int32_t width,
                                  int32_t height, int32_t utf8, geng_wait *wait) {
    GENG_OS_CPATH(name, program, wait);
    int32_t argc = geng_array_length(args);
    geng_bytes **arg = geng_array_items(args);
    /* old when large, as `environment`'s array: each store barriered */
    geng_array *argv_array = geng_array_alloc(argc + 2, sizeof(char *), 0);
    char **argv = geng_array_items(argv_array);
    argv[0] = name;
    geng_write_barrier(argv_array, &argv[0], name);
    for (int32_t k = 0; k < argc; k++) {
        if (holds_nul(arg[k])) return geng_os_fail(wait, EINVAL);
        argv[k + 1] = c_string(arg[k]);
        geng_write_barrier(argv_array, &argv[k + 1], argv[k + 1]);
    }
    argv[argc + 1] = NULL;
    char **env = environment(mode, names, values);
    if (env == NULL) return geng_os_fail(wait, EINVAL);
    int code = 0;
    char *file = look_up(name, search_path(mode, env), &code);
    if (file == NULL) return geng_os_fail(wait, code);

    /* Every descriptor the spawn needs: the working directory, the three
     * pipes, each as [child's end, own end], and a terminal's master. */
    int fds[8] = {-1, -1, -1, -1, -1, -1, -1, -1};
    int *dir = &fds[0], *in = &fds[1], *out = &fds[3], *err = &fds[5], *master = &fds[7];
    char slave[64];
    if (has_cwd) {
        char *d = geng_os_cpath(cwd);
        if (d == NULL) return geng_os_fail(wait, GENG_OS_NUL_IN_PATH + GENG_OS_SECOND);
        do *dir = open(d, O_RDONLY | O_DIRECTORY | O_CLOEXEC);
        while (*dir < 0 && errno == EINTR);
        if (*dir < 0) return geng_os_fail(wait, errno + GENG_OS_SECOND);
    }
    int piped = connection == EXTERNAL || connection == CAPTURED;
    if (piped) {
        int p[2];
        if (connection == EXTERNAL) {
            if (pipe2(p, O_CLOEXEC) < 0) goto failed;
            in[0] = p[0], in[1] = p[1];
        }
        if (pipe2(p, O_CLOEXEC) < 0) goto failed;
        out[0] = p[1], out[1] = p[0];
        if (pipe2(p, O_CLOEXEC) < 0) goto failed;
        err[0] = p[1], err[1] = p[0];
    }
    if (connection == TERMINAL) {
        *master = open_master(columns, rows, width, height, utf8, slave, sizeof slave);
        if (*master < 0) goto failed;
    }

    posix_spawn_file_actions_t actions;
    posix_spawn_file_actions_init(&actions);
#ifdef HAVE_ADDFCHDIR
    if (*dir >= 0) posix_spawn_file_actions_addfchdir_np(&actions, *dir);
#else
    int here = -1;
    if (*dir >= 0) {
        here = open(".", O_PATH | O_DIRECTORY | O_CLOEXEC);
        if (here < 0 || fchdir(*dir) < 0) {
            code = errno;
            if (here >= 0) close(here);
            posix_spawn_file_actions_destroy(&actions);
            close_all(fds, 8);
            return geng_os_fail(wait, code + GENG_OS_SECOND);
        }
    }
#endif
    if (connection == IGNORED || connection == CAPTURED)
        posix_spawn_file_actions_addopen(&actions, 0, "/dev/null", O_RDONLY, 0);
    if (connection == IGNORED) {
        posix_spawn_file_actions_addopen(&actions, 1, "/dev/null", O_WRONLY, 0);
        posix_spawn_file_actions_addopen(&actions, 2, "/dev/null", O_WRONLY, 0);
    }
    if (connection == EXTERNAL) posix_spawn_file_actions_adddup2(&actions, in[0], 0);
    if (piped) {
        posix_spawn_file_actions_adddup2(&actions, out[0], 1);
        posix_spawn_file_actions_adddup2(&actions, err[0], 2);
    }
    if (connection == TERMINAL) {
        posix_spawn_file_actions_addopen(&actions, 0, slave, O_RDWR, 0);
        posix_spawn_file_actions_adddup2(&actions, 0, 1);
        posix_spawn_file_actions_adddup2(&actions, 0, 2);
    }
    /* 0, 1 and 2, and no other */
#ifdef HAVE_ADDCLOSEFROM
    posix_spawn_file_actions_addclosefrom_np(&actions, 3);
#else
    closed_on_exec_from(3);
#endif
    posix_spawnattr_t attributes;
    posix_spawnattr_init(&attributes);
    sigset_t none, every;
    sigemptyset(&none);
    /* glibc's `sigfillset` leaves out the two signals it keeps for itself,
     * and the spawn passes over `SIGKILL` and `SIGSTOP` */
    sigfillset(&every);
    posix_spawnattr_setsigmask(&attributes, &none);
    posix_spawnattr_setsigdefault(&attributes, &every);
    posix_spawnattr_setflags(&attributes, POSIX_SPAWN_SETSIGMASK | POSIX_SPAWN_SETSIGDEF |
                                              (connection == TERMINAL ? POSIX_SPAWN_SETSID : 0));

    int pidfd = -1;
    pid_t pid = 0;
    code = ENOSYS;
#ifdef HAVE_PIDFD_SPAWN
    if (!by_pid) code = pidfd_spawn(&pidfd, file, &actions, &attributes, argv, env);
#endif
    if (code == ENOSYS) {
        code = posix_spawn(&pid, file, &actions, &attributes, argv, env);
        if (code == 0 && !by_pid) {
            pidfd = (int) syscall(SYS_pidfd_open, pid, 0);
            if (pidfd < 0 && errno == ENOSYS) by_pid = 1;
            else if (pidfd < 0) {
                /* started, and with no way to name it: ended, not left */
                code = errno;
                kill(pid, SIGKILL);
                while (waitpid(pid, NULL, 0) < 0 && errno == EINTR) {
                }
            }
        }
        if (code == 0 && by_pid && (code = sigchld_ready()) != 0) {
            kill(pid, SIGKILL);
            while (waitpid(pid, NULL, 0) < 0 && errno == EINTR) {
            }
        }
    }
#ifndef HAVE_ADDFCHDIR
    if (here >= 0) {
        if (fchdir(here) < 0) geng_crash("os: the program's working directory could not be restored after a spawn");
        close(here);
    }
#endif
    posix_spawn_file_actions_destroy(&actions);
    posix_spawnattr_destroy(&attributes);
    if (code != 0) {
        close_all(fds, 8);
        return geng_os_fail(wait, code);
    }

    if (*dir >= 0) close(*dir);
    geng_os_child *child;
    if (pidfd >= 0) {
        child = geng_alloc(sizeof *child, CHILD_HEADER);
        /* its pid kept beside, should `waitid` not take a pidfd */
        *child = (geng_os_child) {.pidfd = pidfd, .pid = pid > 0 ? (int32_t) pid : pid_of_pidfd(pidfd)};
        watch(child);
    } else {
        /* listed from a static: in the old generation (geng_alloc_old) */
        child = geng_alloc_old(sizeof *child, CHILD_HEADER);
        *child = (geng_os_child) {.pidfd = -1, .pid = (int32_t) pid, .next = pid_children};
        pid_children = child;
        sigchld_rearm();
    }
    geng_array *answer = geng_array_alloc(piped ? 4 : connection == TERMINAL ? 2 : 1, sizeof(void *), 0);
    void **items = geng_array_items(answer);
    items[0] = child;
    geng_write_barrier(answer, &items[0], child);
    if (piped) {
        int *ends[3] = {in, out, err};
        for (int k = 0; k < 3; k++) {
            int *end = ends[k];
            if (end[0] >= 0) close(end[0]);
            if (end[1] >= 0) fcntl(end[1], F_SETFL, fcntl(end[1], F_GETFL) | O_NONBLOCK);
            items[k + 1] = geng_os_handle_new(end[1], 1);
            geng_write_barrier(answer, &items[k + 1], items[k + 1]);
        }
    }
    if (connection == TERMINAL) {
        fcntl(*master, F_SETFL, fcntl(*master, F_GETFL) | O_NONBLOCK);
        geng_os_handle *h = geng_os_handle_new(*master, 1);
        h->terminal = 1;
        items[1] = h;
        geng_write_barrier(answer, &items[1], h);
    }
    return geng_os_succeed(wait, geng_slot_P(answer));

failed:
    code = errno;
    close_all(fds, 8);
    return geng_os_fail(wait, code);
}

/* The terminal whose master `handle` is made `columns` by `rows`, which tells
 * the program on it (`SIGWINCH`). A closed handle fails with `EBADF`. */
geng_cancel geng_os_process_resize(void *handle, int32_t columns, int32_t rows, int32_t width, int32_t height,
                                   geng_wait *wait) {
    geng_os_handle *h = handle;
    if (h->fd < 0) return geng_os_fail(wait, EBADF);
    struct winsize window = {.ws_row = (unsigned short) rows,
                             .ws_col = (unsigned short) columns,
                             .ws_xpixel = (unsigned short) width,
                             .ws_ypixel = (unsigned short) height};
    if (ioctl(h->fd, TIOCSWINSZ, &window) < 0) return geng_os_fail(wait, errno);
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* What runs in the foreground of the terminal whose master is `handle`
 * (m3-os.md OS32): none while the session's leader, the program started
 * on it, holds the foreground (its process group is the session's id),
 * else the name of the foreground group's leader, from /proc/PID/comm, or
 * empty when that cannot be read. A terminal whose session has ended has
 * none. A closed handle fails with `EBADF`. */
geng_cancel geng_os_process_foreground(void *handle, geng_wait *wait) {
    geng_os_handle *h = handle;
    if (h->fd < 0) return geng_os_fail(wait, EBADF);
    geng_array *none = geng_array_alloc(0, sizeof(void *), 0);
    pid_t session = tcgetsid(h->fd);
    if (session < 0) {
        if (errno == ENOTTY) return geng_os_succeed(wait, geng_slot_P(none));
        return geng_os_fail(wait, errno);
    }
    pid_t group = tcgetpgrp(h->fd);
    if (group < 0) return geng_os_fail(wait, errno);
    if (group == session) return geng_os_succeed(wait, geng_slot_P(none));
    char path[64], name[64];
    snprintf(path, sizeof path, "/proc/%d/comm", (int) group);
    size_t n = 0;
    int fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd >= 0) {
        ssize_t got;
        do got = read(fd, name, sizeof name);
        while (got < 0 && errno == EINTR);
        n = got > 0 ? (size_t) got : 0;
        close(fd);
    }
    if (n > 0 && name[n - 1] == '\n') n--;
    geng_bytes *b = geng_os_bytes(name, n);
    geng_array *one = geng_array_alloc(1, sizeof(void *), 0);
    void **items = geng_array_items(one);
    items[0] = b;
    geng_write_barrier(one, &items[0], b);
    return geng_os_succeed(wait, geng_slot_P(one));
}

/* The working directory of the program started on the terminal whose
 * master is `handle` (m3-os.md OS33): the session leader's, from
 * /proc/SID/cwd, which a shell's `cd` moves. None once the session has
 * ended, or the process is gone. A closed handle fails with `EBADF`. */
geng_cancel geng_os_process_directory(void *handle, geng_wait *wait) {
    geng_os_handle *h = handle;
    if (h->fd < 0) return geng_os_fail(wait, EBADF);
    geng_array *none = geng_array_alloc(0, sizeof(void *), 0);
    pid_t session = tcgetsid(h->fd);
    if (session < 0) {
        if (errno == ENOTTY) return geng_os_succeed(wait, geng_slot_P(none));
        return geng_os_fail(wait, errno);
    }
    char link[64];
    snprintf(link, sizeof link, "/proc/%d/cwd", (int) session);
    for (size_t size = 256;; size *= 2) {
        char *buffer = geng_alloc_atomic(size, GENG_HEADER_RAW(size));
        ssize_t n = readlink(link, buffer, size);
        if (n < 0) {
            if (errno == ENOENT || errno == ESRCH) return geng_os_succeed(wait, geng_slot_P(none));
            return geng_os_fail(wait, errno);
        }
        if ((size_t) n < size) {
            /* a directory removed since the shell went into it names
             * nothing: none, as for a process gone (§OS53) */
            if (geng_os_deleted(buffer, (size_t) n)) return geng_os_succeed(wait, geng_slot_P(none));
            geng_bytes *b = geng_os_bytes(buffer, (size_t) n);
            geng_array *one = geng_array_alloc(1, sizeof(void *), 0);
            void **items = geng_array_items(one);
            items[0] = b;
            geng_write_barrier(one, &items[0], b);
            return geng_os_succeed(wait, geng_slot_P(one));
        }
    }
}

/* EXIT */

static int reap(geng_os_child *child);

/* `SIGCHLD`'s handler: a byte to the pipe, which is never full for long
 * since each read takes all of it. */
static void sigchld(int signal) {
    (void) signal;
    int saved = errno;
    char one = 1;
    ssize_t n = write(sigchld_pipe[1], &one, 1);
    (void) n;
    errno = saved;
}

/* Every child named by pid asked whether it has exited, and the wait on the
 * pipe made again while any is left. */
static void sigchld_readable(void *env, short revents) {
    (void) env;
    (void) revents;
    sigchld_watch = NULL;
    char drain[64];
    while (read(sigchld_pipe[0], drain, sizeof drain) > 0) {
    }
    for (geng_os_child *c = pid_children, *next; c != NULL; c = next) {
        next = c->next;
        reap(c);
    }
    sigchld_rearm();
}

/* The wait on the pipe while a child named by pid is left, quiet unless a
 * `waitForExit` is parked on one of them. */
static void sigchld_rearm(void) {
    if (pid_children == NULL) {
        if (sigchld_watch != NULL) geng_io_cancel(sigchld_watch);
        sigchld_watch = NULL;
        return;
    }
    if (sigchld_watch == NULL) sigchld_watch = geng_io_wait(sigchld_pipe[0], POLLIN, sigchld_readable, NULL);
    int parked = 0;
    for (geng_os_child *c = pid_children; c != NULL; c = c->next)
        if (c->waiters != NULL) parked = 1;
    geng_io_quiet(sigchld_watch, !parked);
}

/* The pipe and the handler, made once; a byte written at once, so that a
 * child that ended before the handler was there is asked about too.
 * Answers 0, or errno. */
static int sigchld_ready(void) {
    if (sigchld_pipe[0] < 0) {
        if (pipe2(sigchld_pipe, O_CLOEXEC | O_NONBLOCK) < 0) return errno;
        struct sigaction on;
        memset(&on, 0, sizeof on);
        on.sa_handler = sigchld;
        on.sa_flags = SA_RESTART | SA_NOCLDSTOP;
        sigemptyset(&on.sa_mask);
        if (sigaction(SIGCHLD, &on, NULL) < 0) return errno;
    }
    sigchld(SIGCHLD);
    return 0;
}

/* `reap` for a child named by pid: `waitpid` on it, which `ECHILD` answers
 * when it was reaped by the kernel (`SIGCHLD` ignored), as an exit with no
 * code of its own; dropped from the list once it has exited. */
/* A status from `waitpid` as the child's ending. */
static void ended(geng_os_child *child, int status) {
    if (WIFEXITED(status)) {
        child->kind = ENDED_EXITED;
        child->code = WEXITSTATUS(status);
    } else if (WIFSIGNALED(status)) {
        child->kind = ENDED_SIGNALED;
        child->code = WTERMSIG(status);
    } else {
        child->kind = ENDED_UNKNOWN;
        child->code = -1;
    }
}

static int reap_pid(geng_os_child *child) {
    int status = 0;
    pid_t r;
    do r = waitpid((pid_t) child->pid, &status, WNOHANG);
    while (r < 0 && errno == EINTR);
    if (r == 0) return 0;
    child->exited = 1;
    if (r > 0) ended(child, status);
    else {
        child->kind = ENDED_UNKNOWN;
        child->code = -1;
    }
    for (geng_os_child **at = &pid_children; *at != NULL; at = &(*at)->next)
        if (*at == child) {
            *at = child->next;
            break;
        }
    child->next = NULL;
    for (exit_wait *w = child->waiters; w != NULL; w = w->next) geng_succeed(w->wait, geng_slot_I4(child->code));
    child->waiters = NULL;
    sigchld_rearm();
    return 1;
}

/* Reap the child if it has exited: 1 when it has, with its code kept, its
 * wait cancelled, its pidfd closed and every `waitForExit` parked on it
 * answered. A child that `waitid` cannot find (`ECHILD`), which is how it
 * is when the program was started with `SIGCHLD` ignored and the kernel
 * reaped it, has exited with no code of its own. A kernel without
 * `waitid(P_PIDFD)` (`EINVAL`, `ENOSYS`) is not an exit: the child is
 * reaped by its pid from then on (m3-os.md §OS49). */
static int reap(geng_os_child *child) {
    if (child->exited) return 1;
    if (child->pidfd < 0) return reap_pid(child);
    int32_t code = -1;
    int32_t kind = ENDED_UNKNOWN;
    if (!no_waitid_pidfd) {
        siginfo_t info;
        memset(&info, 0, sizeof info);
        int r;
        do r = waitid(P_PIDFD, (id_t) child->pidfd, &info, WEXITED | WNOHANG);
        while (r < 0 && errno == EINTR);
        if (r < 0 && (errno == EINVAL || errno == ENOSYS) && child->pid > 0) no_waitid_pidfd = 1;
        else if (r == 0 && info.si_pid == 0) return 0;
        else if (r == 0 && info.si_code == CLD_EXITED) {
            kind = ENDED_EXITED;
            code = info.si_status;
        } else if (r == 0 && (info.si_code == CLD_KILLED || info.si_code == CLD_DUMPED)) {
            kind = ENDED_SIGNALED;
            code = info.si_status;
        }
    }
    if (no_waitid_pidfd) {
        int status = 0;
        pid_t r;
        do r = waitpid((pid_t) child->pid, &status, WNOHANG);
        while (r < 0 && errno == EINTR);
        if (r == 0) return 0;
        if (r > 0) {
            geng_os_child seen;
            ended(&seen, status);
            kind = seen.kind;
            code = seen.code;
        }
    }
    child->exited = 1;
    child->code = code;
    child->kind = kind;
    if (child->watch != NULL) geng_io_cancel(child->watch);
    child->watch = NULL;
    close(child->pidfd);
    child->pidfd = -1;
    for (exit_wait *w = child->waiters; w != NULL; w = w->next) geng_succeed(w->wait, geng_slot_I4(child->code));
    child->waiters = NULL;
    return 1;
}

static void exited(void *env, short revents) {
    (void) revents;
    geng_os_child *child = env;
    child->watch = NULL;
    if (!reap(child)) watch(child);
}

/* The wait on the child's pidfd, quiet unless a `waitForExit` is parked. */
static void watch(geng_os_child *child) {
    child->watch = geng_io_wait(child->pidfd, POLLIN, exited, child);
    geng_write_barrier(child, &child->watch, child->watch);
    geng_io_quiet(child->watch, child->waiters == NULL);
}

static geng_task *exit_stop(void *env) {
    exit_wait *w = env;
    geng_os_child *child = w->child;
    if (child->waiters == w) {
        child->waiters = w->next;
        geng_write_barrier(child, &child->waiters, w->next);
    } else {
        for (exit_wait *before = child->waiters; before != NULL; before = before->next)
            if (before->next == w) {
                before->next = w->next;
                geng_write_barrier(before, &before->next, w->next);
                break;
            }
    }
    if (child->waiters == NULL && child->watch != NULL) geng_io_quiet(child->watch, 1);
    if (child->pidfd < 0 && !child->exited) sigchld_rearm();
    return NULL;
}

/* The child's exit code, once it has exited: at once when it has, and the
 * same code however many times it is asked. */
geng_cancel geng_os_process_wait(void *handle, geng_wait *wait) {
    geng_os_child *child = handle;
    if (reap(child)) return geng_os_succeed(wait, geng_slot_I4(child->code));
    exit_wait *w = geng_alloc(sizeof *w, EXIT_WAIT_HEADER);
    *w = (exit_wait) {.child = child, .wait = wait, .next = child->waiters};
    child->waiters = w;
    geng_write_barrier(child, &child->waiters, w);
    if (child->watch != NULL) geng_io_quiet(child->watch, 0);
    else sigchld_rearm();
    return (geng_cancel) {exit_stop, w};
}

/* `SIGTERM`, as node's `kill` sends by default, through the pidfd. A child
 * that has exited is left alone, reaped or not. */
geng_cancel geng_os_process_kill(void *handle, geng_wait *wait) {
    geng_os_child *child = handle;
    if (child->exited) return geng_os_succeed(wait, geng_slot_U(0));
    if (child->pidfd >= 0) syscall(SYS_pidfd_send_signal, child->pidfd, SIGTERM, NULL, 0);
    else kill((pid_t) child->pid, SIGTERM);
    return geng_os_succeed(wait, geng_slot_U(0));
}

/* `SIGKILL`, which a child cannot catch (m3-os.md §OS43), as `kill` sends
 * its signal: through the pidfd, and never to a child that has exited, so
 * never to another process that has its id since. */
geng_cancel geng_os_process_killForcibly(void *handle, geng_wait *wait) {
    geng_os_child *child = handle;
    if (child->exited) return geng_os_succeed(wait, geng_slot_U(0));
    if (child->pidfd >= 0) syscall(SYS_pidfd_send_signal, child->pidfd, SIGKILL, NULL, 0);
    else kill((pid_t) child->pid, SIGKILL);
    return geng_os_succeed(wait, geng_slot_U(0));
}


/* This process's id (Os.Process.currentId). */
geng_cancel geng_os_process_current_id(geng_wait *wait) {
    return geng_os_succeed(wait, geng_slot_I4((int32_t) getpid()));
}

/* Whether a process with this id runs (Os.Process.isRunning): kill with no
 * signal, and EPERM a process of another user's, which runs. */
/* Whether the number `geng_os_process_wait` answered for an ended child is
 * a status or a signal, or neither (Dnene138). */
geng_cancel geng_os_process_ending(void *handle, geng_wait *wait) {
    geng_os_child *child = handle;
    return geng_os_succeed(wait, geng_slot_I4(child->exited ? child->kind : ENDED_UNKNOWN));
}

geng_cancel geng_os_process_running(int32_t pid, geng_wait *wait) {
    int running = pid > 0 && (kill((pid_t) pid, 0) == 0 || errno == EPERM);
    return geng_os_succeed(wait, geng_slot_I4(running ? 1 : 0));
}
