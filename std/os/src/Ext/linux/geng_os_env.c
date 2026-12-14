/* `Os.Env`'s rows (geng-lang docs/m3-os.md §OS18): D193's convention in C, as
 * `core`'s are, answering at once with nothing to cancel. The arguments and
 * the variables are handed over as the bytes the kernel gave, and `Os.Env`
 * repairs them to `String`s (D528). The working directory and the home
 * directory are §OS19's, and fail as `Os.File`'s rows do (`geng_os.h`). */

#define _GNU_SOURCE

#include <pwd.h>
#include <sys/ioctl.h>
#include <stdlib.h>
#include <unistd.h>

#include "geng_os.h"

extern char **environ;

/* The arguments after the program's name. */
geng_cancel geng_os_env_args(geng_wait *wait) {
    int argc = geng_argc();
    char **argv = geng_argv();
    int32_t count = argc > 1 ? argc - 1 : 0;
    geng_array *args = geng_array_alloc(count, sizeof(void *), 0);
    void **items = geng_array_items(args);
    for (int32_t k = 0; k < count; k++) {
        items[k] = geng_os_bytes(argv[k + 1], strlen(argv[k + 1]));
        geng_write_barrier(args, &items[k], items[k]);
    }
    geng_succeed(wait, geng_slot_P(args));
    return (geng_cancel) {0};
}

/* Every variable in `environ`'s order, each a two-element array of its name
 * and its value, split at the first `=` after the name's first byte, as
 * Rust's `vars_os` does. An entry with no `=` there has no value and is left
 * out, as Rust and Python leave it. */
geng_cancel geng_os_env_variables(geng_wait *wait) {
    int32_t count = 0;
    for (char **e = environ; *e != NULL; e++) {
        if (**e != 0 && strchr(*e + 1, '=') != NULL) count++;
    }
    geng_array *variables = geng_array_alloc(count, sizeof(void *), 0);
    void **items = geng_array_items(variables);
    int32_t k = 0;
    for (char **e = environ; *e != NULL && k < count; e++) {
        char *equals = **e == 0 ? NULL : strchr(*e + 1, '=');
        if (equals == NULL) continue;
        geng_array *pair = geng_array_alloc(2, sizeof(void *), 0);
        void **two = geng_array_items(pair);
        two[0] = geng_os_bytes(*e, (size_t) (equals - *e));
        geng_write_barrier(pair, &two[0], two[0]);
        two[1] = geng_os_bytes(equals + 1, strlen(equals + 1));
        geng_write_barrier(pair, &two[1], two[1]);
        items[k] = pair;
        geng_write_barrier(variables, &items[k], pair);
        k++;
    }
    geng_succeed(wait, geng_slot_P(variables));
    return (geng_cancel) {0};
}

geng_cancel geng_os_env_setExitCode(int32_t code, geng_wait *wait) {
    geng_set_exit_status(code);
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}

/* Never answers: the program ends here. */
geng_cancel geng_os_env_exitWithCode(int32_t code, geng_wait *wait) {
    (void) wait;
    geng_exit(code);
}

/* getcwd(3), with a buffer that grows until the path fits. Fails with the
 * code when the working directory has been removed (`ENOENT`) or cannot be
 * read (`EACCES`). */
geng_cancel geng_os_env_workingDirectory(geng_wait *wait) {
    for (size_t size = 256;; size *= 2) {
        char *buffer = geng_alloc_atomic(size, GENG_HEADER_RAW(size));
        if (getcwd(buffer, size) != NULL) return geng_os_succeed(wait, geng_slot_P(geng_os_bytes(buffer, strlen(buffer))));
        if (errno != ERANGE) return geng_os_fail(wait, errno);
    }
}

/* `HOME` when it is set and not empty, as Rust's `env::home_dir` and
 * Python's `expanduser` answer on Linux, and otherwise the user's entry in
 * the password database. Fails with `ENOENT` when neither says. */
geng_cancel geng_os_env_homeDirectory(geng_wait *wait) {
    const char *home = getenv("HOME");
    if (home != NULL && home[0] != 0) return geng_os_succeed(wait, geng_slot_P(geng_os_bytes(home, strlen(home))));
    struct passwd entry;
    struct passwd *found = NULL;
    char buffer[4096];
    int code = getpwuid_r(getuid(), &entry, buffer, sizeof buffer, &found);
    if (found == NULL || found->pw_dir == NULL || found->pw_dir[0] == 0) return geng_os_fail(wait, code != 0 ? code : ENOENT);
    return geng_os_succeed(wait, geng_slot_P(geng_os_bytes(found->pw_dir, strlen(found->pw_dir))));
}


/* The terminal standard output is: its columns times 65536 and its rows, or
 * -1 when standard output is not a terminal. A terminal that says 0 columns
 * or rows, as a pty nobody has sized does, answers 0 for each. */
static int32_t geng_os_env_terminal(int fd) {
    if (!isatty(fd)) return -1;
    struct winsize size = {0};
    if (ioctl(fd, TIOCGWINSZ, &size) != 0) size.ws_col = size.ws_row = 0;
    /* held to 32,767 each, so the packing cannot pass INT32_MAX: a terminal
     * claiming 32,768 columns read as not one (a security review's N9) */
    int32_t columns = size.ws_col > 32767 ? 32767 : size.ws_col, rows = size.ws_row > 32767 ? 32767 : size.ws_row;
    return columns * 65536 + rows;
}

geng_cancel geng_os_env_standardOutputTerminal(geng_wait *wait) {
    return geng_os_succeed(wait, geng_slot_I4(geng_os_env_terminal(1)));
}

/* The same for standard error. */
geng_cancel geng_os_env_standardErrorTerminal(geng_wait *wait) {
    return geng_os_succeed(wait, geng_slot_I4(geng_os_env_terminal(2)));
}

/* readlink(2) of /proc/self/exe, with a buffer that grows until the path
 * fits (Dnene40). A file removed or replaced since the program started reads
 * with " (deleted)" after it, which names nothing: the answer is then
 * /proc/self/exe itself, which a spawn runs as this program's own image,
 * where a path with the suffix failed `NotFound` (m3-os.md §OS53). */
geng_cancel geng_os_env_executable(geng_wait *wait) {
    for (size_t size = 256;; size *= 2) {
        char *buffer = geng_alloc_atomic(size, GENG_HEADER_RAW(size));
        ssize_t n = readlink("/proc/self/exe", buffer, size);
        if (n < 0) return geng_os_fail(wait, errno);
        if ((size_t) n < size) {
            if (geng_os_deleted(buffer, (size_t) n)) return geng_os_succeed(wait, geng_slot_P(geng_os_bytes("/proc/self/exe", 14)));
            return geng_os_succeed(wait, geng_slot_P(geng_os_bytes(buffer, (size_t) n)));
        }
    }
}
