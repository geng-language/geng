// m3-os.md §OS25: what a pty master answers at its end, on a resize and when
// closed, on this kernel. cc -O1 -o pty-end pty-end.c && ./pty-end
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
#include <termios.h>
#include <unistd.h>
extern char **environ;

static int spawn_on(const char *cmd, pid_t *pid) {
    int m = posix_openpt(O_RDWR | O_NOCTTY | O_CLOEXEC);
    char s[64];
    grantpt(m); unlockpt(m); ptsname_r(m, s, sizeof s);
    struct winsize w = {.ws_row = 50, .ws_col = 160};
    ioctl(m, TIOCSWINSZ, &w);
    posix_spawn_file_actions_t a; posix_spawn_file_actions_init(&a);
    posix_spawn_file_actions_addopen(&a, 0, s, O_RDWR, 0);
    posix_spawn_file_actions_adddup2(&a, 0, 1);
    posix_spawn_file_actions_adddup2(&a, 0, 2);
    posix_spawnattr_t at; posix_spawnattr_init(&at);
    posix_spawnattr_setflags(&at, POSIX_SPAWN_SETSID);
    char *argv[] = {"sh", "-c", (char *) cmd, NULL};
    if (posix_spawnp(pid, "sh", &a, &at, argv, environ)) { perror("spawn"); exit(1); }
    fcntl(m, F_SETFL, fcntl(m, F_GETFL) | O_NONBLOCK);
    return m;
}

static const char *ev(short r) {
    static char b[64]; b[0] = 0;
    if (r & POLLIN) strcat(b, "IN ");
    if (r & POLLOUT) strcat(b, "OUT ");
    if (r & POLLHUP) strcat(b, "HUP ");
    if (r & POLLERR) strcat(b, "ERR ");
    return b;
}

// read until EIO, reporting poll's events and each read
static long drain(int m, int verbose) {
    long total = 0; int reads = 0;
    char buf[65536];
    for (;;) {
        struct pollfd p = {.fd = m, .events = POLLIN};
        int k = poll(&p, 1, 3000);
        if (k == 0) { printf("  poll timed out after %ld bytes\n", total); return total; }
        ssize_t n = read(m, buf, sizeof buf);
        if (n > 0) { total += n; reads++; continue; }
        if (n < 0 && errno == EAGAIN) { if (verbose) printf("  poll %s then EAGAIN\n", ev(p.revents)); continue; }
        printf("  poll %s -> read %zd %s after %ld bytes in %d reads\n", ev(p.revents), n, n < 0 ? strerror(errno) : "", total, reads);
        return total;
    }
}

int main(void) {
    pid_t pid; int st;
    puts("1. output then exit: 300,000 bytes written, then the shell ends");
    int m = spawn_on("head -c 300000 /dev/zero | tr '\\0' y", &pid);
    usleep(200000);
    drain(m, 0);
    waitpid(pid, &st, 0);
    char c = 'x'; ssize_t w = write(m, &c, 1);
    printf("  write after the end: %zd %s\n", w, w < 0 ? strerror(errno) : "");
    struct winsize ws = {.ws_row = 10, .ws_col = 10};
    printf("  TIOCSWINSZ after the end: %d\n", ioctl(m, TIOCSWINSZ, &ws));
    close(m);

    puts("2. the shell ends with a background job still sleeping, which would write later");
    m = spawn_on("(sleep 1; echo late) & echo early", &pid);
    waitpid(pid, &st, 0);
    puts("  child reaped");
    drain(m, 0);
    close(m);

    puts("3. the master closed while the child runs: what the child sees");
    m = spawn_on("trap 'exit 7' HUP; while :; do sleep 0.05; done", &pid);
    usleep(200000); close(m);
    waitpid(pid, &st, 0);
    printf("  child: %s %d\n", WIFSIGNALED(st) ? "signal" : "exit", WIFSIGNALED(st) ? WTERMSIG(st) : WEXITSTATUS(st));

    puts("4. a resize while running: does the child get SIGWINCH and the size");
    m = spawn_on("trap 'stty size; exit 0' WINCH; while :; do sleep 0.05; done", &pid);
    usleep(200000);
    ws.ws_row = 33; ws.ws_col = 99; ioctl(m, TIOCSWINSZ, &ws);
    drain(m, 0); waitpid(pid, &st, 0); close(m);

    puts("5. the slave's termios as the kernel makes it");
    m = spawn_on("stty -a | tail -4", &pid);
    char buf[4096]; usleep(300000); ssize_t n = read(m, buf, sizeof buf - 1); if (n > 0) { buf[n] = 0; fputs(buf, stdout); }
    waitpid(pid, &st, 0); close(m);
    puts("6. read at once after the spawn, the child writing after 200 ms (x100)");
    int early = 0;
    for (int i = 0; i < 100; i++) {
        m = spawn_on("sleep 0.2; echo x", &pid);
        char b2[64]; ssize_t r = read(m, b2, sizeof b2);
        if (!(r < 0 && errno == EAGAIN)) early++;
        struct pollfd p = {.fd = m, .events = POLLIN};
        poll(&p, 1, 0);
        if (p.revents & POLLHUP) early++;
        kill(pid, SIGKILL); waitpid(pid, &st, 0); close(m);
    }
    printf("  an end or data before the child wrote: %d of 100\n", early);
    return 0;
}
