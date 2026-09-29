/* How long one read of a regular file keeps the thread that makes it, from the
 * page cache and cold (m3-os.md §OS4). posix_fadvise(DONTNEED) drops the
 * file's pages without root.   coldread FILE */
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}

static double readall(const char *path, int cold, long *size) {
    int fd = open(path, O_RDONLY);
    if (cold) { fdatasync(fd); posix_fadvise(fd, 0, 0, POSIX_FADV_DONTNEED); }
    struct stat st;
    fstat(fd, &st);
    char *buf = malloc(st.st_size);
    double a = now();
    long got = 0;
    while (got < st.st_size) {
        ssize_t n = read(fd, buf + got, st.st_size - got);
        if (n <= 0) break;
        got += n;
    }
    double b = now();
    close(fd);
    free(buf);
    *size = got;
    return b - a;
}

int main(int argc, char **argv) {
    for (int i = 1; i < argc; i++) {
        long size;
        for (int cold = 1; cold >= 0; cold--) {
            double best = 1e9;
            for (int round = 0; round < 3; round++) { double t = readall(argv[i], cold, &size); if (t < best) best = t; }
            printf("%s\t%.1f MB\t%s\t%.3f ms\n", argv[i], size / 1e6, cold ? "cold" : "cached", best * 1e3);
        }
    }
    return 0;
}
