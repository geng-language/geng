/* What starting a child and waiting for it costs natively, by fork and exec
 * and by posix_spawn, with a heap of HEAP_MB megabytes touched first, since a
 * Geng program's Boehm heap is what fork has to copy the page tables of
 * (m3-os.md §OS5).   spawn HEAP_MB N */
#define _GNU_SOURCE
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

extern char **environ;

static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}

int main(int argc, char **argv) {
    long mb = atol(argv[1]), n = atol(argv[2]);
    char *heap = malloc(mb << 20);
    memset(heap, 1, mb << 20);
    char *args[] = { "/bin/true", NULL };
    for (int way = 0; way < 2; way++) {
        double a = now();
        for (long i = 0; i < n; i++) {
            pid_t pid;
            if (way == 0) {
                pid = fork();
                if (pid == 0) { execve(args[0], args, environ); _exit(127); }
            } else {
                posix_spawn(&pid, args[0], NULL, NULL, args, environ);
            }
            int status;
            waitpid(pid, &status, 0);
        }
        printf("%s\theap %ld MB\t%.1f us/child\n", way ? "posix_spawn" : "fork+exec", mb, (now() - a) / n * 1e6);
    }
    return heap[12345] == 2;
}
