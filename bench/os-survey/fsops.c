/* What a file operation costs natively, run where the scheduler runs and
 * handed to a worker thread (m3-os.md §OS4).
 *
 *   fsops stat PATH N        N stats of one path, in place and through a worker
 *   fsops walk DIR           list, stat and read every file under DIR, each way
 *
 * "worker" is libuv's shape as the §E18 scheduler would have it: the scheduler
 * thread queues a request, a worker thread runs the system call and writes an
 * eventfd, and the scheduler, parked in poll(2) on that eventfd, takes the
 * answer. One request is outstanding at a time, as a Task chain has it. */
#define _GNU_SOURCE
#include <dirent.h>
#include <fcntl.h>
#include <poll.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/eventfd.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}

typedef struct { int kind; const char *path; struct stat st; char *buf; size_t len; int result; } req;

static long bytes_read;

static int do_stat(req *r) { return r->result = stat(r->path, &r->st); }

static int do_read(req *r) {
    int fd = open(r->path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) return r->result = -1;
    struct stat st;
    fstat(fd, &st);
    r->buf = malloc(st.st_size + 1);
    size_t got = 0;
    while (got < (size_t)st.st_size) {
        ssize_t n = read(fd, r->buf + got, st.st_size - got);
        if (n <= 0) break;
        got += n;
    }
    close(fd);
    r->len = got;
    return r->result = 0;
}

static void run(req *r) { if (r->kind == 0) do_stat(r); else do_read(r); }

/* the worker */
static pthread_mutex_t mu = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t cv = PTHREAD_COND_INITIALIZER;
static req *pending;
static int done_fd;

static void *worker(void *arg) {
    (void)arg;
    for (;;) {
        pthread_mutex_lock(&mu);
        while (!pending) pthread_cond_wait(&cv, &mu);
        req *r = pending;
        pending = NULL;
        pthread_mutex_unlock(&mu);
        run(r);
        uint64_t one = 1;
        (void)!write(done_fd, &one, 8);
    }
    return NULL;
}

static int use_worker;

static void submit(req *r) {
    if (!use_worker) { run(r); return; }
    pthread_mutex_lock(&mu);
    pending = r;
    pthread_cond_signal(&cv);
    pthread_mutex_unlock(&mu);
    struct pollfd p = { .fd = done_fd, .events = POLLIN };
    poll(&p, 1, -1);
    uint64_t v;
    (void)!read(done_fd, &v, 8);
}

static long files, dirs;

static void walk(const char *dir) {
    DIR *d = opendir(dir);  /* listing stays in place in both: getdents is one call a few entries */
    if (!d) return;
    dirs++;
    struct dirent *e;
    char path[4096];
    while ((e = readdir(d))) {
        if (e->d_name[0] == '.') continue;
        snprintf(path, sizeof path, "%s/%s", dir, e->d_name);
        req r = { .kind = 0, .path = path };
        submit(&r);
        if (r.result) continue;
        if (S_ISDIR(r.st.st_mode)) { walk(path); continue; }
        if (!S_ISREG(r.st.st_mode)) continue;
        req rr = { .kind = 1, .path = path };
        submit(&rr);
        files++;
        bytes_read += rr.len;
        free(rr.buf);
    }
    closedir(d);
}

int main(int argc, char **argv) {
    done_fd = eventfd(0, EFD_CLOEXEC);
    pthread_t t;
    pthread_create(&t, NULL, worker, NULL);
    if (argc == 4 && !strcmp(argv[1], "stat")) {
        long n = atol(argv[3]);
        for (use_worker = 0; use_worker < 2; use_worker++) {
            double best = 1e9;
            for (int round = 0; round < 5; round++) {
                double a = now();
                for (long i = 0; i < n; i++) { req r = { .kind = 0, .path = argv[2] }; submit(&r); }
                double b = now();
                if (b - a < best) best = b - a;
            }
            printf("stat\t%s\t%.3f us/op\n", use_worker ? "worker" : "in place", best / n * 1e6);
        }
    } else if (argc == 3 && !strcmp(argv[1], "walk")) {
        for (use_worker = 0; use_worker < 2; use_worker++) {
            double best = 1e9;
            for (int round = 0; round < 5; round++) {
                files = dirs = bytes_read = 0;
                double a = now();
                walk(argv[2]);
                double b = now();
                if (b - a < best) best = b - a;
            }
            printf("walk\t%s\t%ld dirs\t%ld files\t%.1f MB\t%.1f ms\n", use_worker ? "worker" : "in place",
                   dirs, files, bytes_read / 1e6, best * 1e3);
        }
    } else {
        fprintf(stderr, "usage: fsops stat PATH N | fsops walk DIR\n");
        return 2;
    }
    return 0;
}
