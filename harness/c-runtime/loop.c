/* The scheduler's loop with descriptors in it (D527, geng-lang docs/m3-os.md
 * §OS16), held before any row waits on one. `harness/native.py` runs this.
 *
 * Each scenario is a process of its own, named by the first argument, since
 * `geng_run_main` runs once. `main`'s task is a binding written in C that
 * waits on pipes and timers through the runtime's own calls, as a row will,
 * and writes what it saw into `seen`; the program checks `seen` and the
 * arguments after `main` completes and prints `ok` and the scenario, or what
 * it saw instead and status 2. `stall` and `quiet-stall` are the exceptions:
 * the loop reports them, and the harness checks the message and status 1. A
 * quiet wait (D774) is one the stall rule does not count. */

#define _GNU_SOURCE

#include <fcntl.h>
#include <poll.h>
#include <pthread.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include "geng.h"

static const char *scenario;
static char seen[256];
static geng_wait *main_wait;

static void note(const char *what) {
    if (seen[0]) strcat(seen, " ");
    strcat(seen, what);
}

static void finish(void) { geng_succeed(main_wait, geng_slot_U(0)); }

static void finish_later(void *ignored) {
    (void) ignored;
    finish();
}

static int pipe_of(int fds[2]) {
    if (pipe2(fds, O_NONBLOCK | O_CLOEXEC) != 0) {
        perror("pipe2");
        return 0;
    }
    return 1;
}

/* order: a timer at 0 ms, then one at 20 ms that writes into a pipe, and the
 * wait on the pipe's other end answered after it. */

static int order_fds[2];

static void order_zero(void *ignored) {
    (void) ignored;
    note("t0");
}

static void order_write(void *ignored) {
    (void) ignored;
    note("t20");
    if (write(order_fds[1], "x", 1) != 1) note("write failed");
}

static void order_read(void *ignored, short revents) {
    (void) ignored;
    char c = 0;
    if ((revents & POLLIN) && read(order_fds[0], &c, 1) == 1 && c == 'x') note("in:x");
    else note("in:wrong");
    finish();
}

/* timer-beside-io: a wait on a pipe nothing writes, and a timer that ends
 * `main` while it is still waited on. */

static int beside_fds[2];
static double beside_started;

static void never(void *ignored, short revents) {
    (void) ignored;
    (void) revents;
    note("never");
}

static void beside_fire(void *ignored) {
    (void) ignored;
    note(geng_now_monotonic() - beside_started >= 10 ? "t10" : "t-early");
    finish();
}

/* cancel-in-round: two pipes ready in the same poll; the first `ready`
 * cancels the second, which must not run. */

static int round_a[2], round_b[2];
static geng_io *round_b_io;

static void round_first(void *ignored, short revents) {
    (void) ignored;
    (void) revents;
    note("a");
    geng_io_cancel(round_b_io);
    geng_timer_start(0, finish_later, NULL);
}

static void round_second(void *ignored, short revents) {
    (void) ignored;
    (void) revents;
    note("b");
}

/* hangup: the write end closed; the wait is answered with POLLHUP. */

static void hangup(void *ignored, short revents) {
    (void) ignored;
    note(revents & POLLHUP ? "hup" : "no-hup");
    finish();
}

/* io-only: no timer at all, only a wait, which another thread answers after
 * 50 ms. The loop must wait for it rather than report a stall. */

static int only_fds[2];

static void *only_writer(void *ignored) {
    (void) ignored;
    struct timespec t = {0, 50 * 1000000L};
    nanosleep(&t, NULL);
    if (write(only_fds[1], "y", 1) != 1) perror("write");
    return NULL;
}

static void only_read(void *ignored, short revents) {
    (void) ignored;
    char c = 0;
    note((revents & POLLIN) && read(only_fds[0], &c, 1) == 1 && c == 'y' ? "in:y" : "in:wrong");
    finish();
}

/* quiet-answered: a quiet wait (D774) is polled like any other: a timer at
 * 10 ms writes into its pipe, its `ready` runs, and a timer at 30 ms ends
 * `main`, which the quiet wait could not have kept alive. */

static int quiet_fds[2];

static void quiet_write(void *ignored) {
    (void) ignored;
    note("t10");
    if (write(quiet_fds[1], "q", 1) != 1) note("write failed");
}

static void quiet_read(void *ignored, short revents) {
    (void) ignored;
    char c = 0;
    note((revents & POLLIN) && read(quiet_fds[0], &c, 1) == 1 && c == 'q' ? "in:q" : "in:wrong");
}

static void quiet_end(void *ignored) {
    (void) ignored;
    note("t30");
    finish();
}

/* quiet-loud-again: a wait made quiet and then counted again, which another
 * thread answers after 50 ms, as in io-only. The loop must wait for it. */

static geng_cancel main_run(void *env, geng_wait *wait) {
    (void) env;
    main_wait = wait;
    if (strcmp(scenario, "order") == 0) {
        if (!pipe_of(order_fds)) return (geng_cancel) {0};
        geng_io_wait(order_fds[0], POLLIN, order_read, NULL);
        geng_timer_start(20, order_write, NULL);
        geng_timer_start(0, order_zero, NULL);
    } else if (strcmp(scenario, "timer-beside-io") == 0) {
        if (!pipe_of(beside_fds)) return (geng_cancel) {0};
        beside_started = geng_now_monotonic();
        geng_io_wait(beside_fds[0], POLLIN, never, NULL);
        geng_timer_start(10, beside_fire, NULL);
    } else if (strcmp(scenario, "cancel-in-round") == 0) {
        if (!pipe_of(round_a) || !pipe_of(round_b)) return (geng_cancel) {0};
        if (write(round_a[1], "a", 1) != 1 || write(round_b[1], "b", 1) != 1) note("write failed");
        geng_io_wait(round_a[0], POLLIN, round_first, NULL);
        round_b_io = geng_io_wait(round_b[0], POLLIN, round_second, NULL);
    } else if (strcmp(scenario, "hangup") == 0) {
        int fds[2];
        if (!pipe_of(fds)) return (geng_cancel) {0};
        close(fds[1]);
        geng_io_wait(fds[0], POLLIN, hangup, NULL);
    } else if (strcmp(scenario, "io-only") == 0) {
        if (!pipe_of(only_fds)) return (geng_cancel) {0};
        geng_io_wait(only_fds[0], POLLIN, only_read, NULL);
        pthread_t t;
        pthread_create(&t, NULL, only_writer, NULL);
        pthread_detach(t);
    } else if (strcmp(scenario, "quiet-answered") == 0) {
        if (!pipe_of(quiet_fds)) return (geng_cancel) {0};
        geng_io_quiet(geng_io_wait(quiet_fds[0], POLLIN, quiet_read, NULL), 1);
        geng_timer_start(10, quiet_write, NULL);
        geng_timer_start(30, quiet_end, NULL);
    } else if (strcmp(scenario, "quiet-loud-again") == 0) {
        if (!pipe_of(only_fds)) return (geng_cancel) {0};
        geng_io *io = geng_io_wait(only_fds[0], POLLIN, only_read, NULL);
        geng_io_quiet(io, 1);
        geng_io_quiet(io, 0);
        pthread_t t;
        pthread_create(&t, NULL, only_writer, NULL);
        pthread_detach(t);
    } else if (strcmp(scenario, "stall") == 0) {
        int fds[2];
        if (!pipe_of(fds)) return (geng_cancel) {0};
        geng_io_cancel(geng_io_wait(fds[0], POLLIN, never, NULL));
    } else if (strcmp(scenario, "quiet-stall") == 0) {
        int fds[2];
        if (!pipe_of(fds)) return (geng_cancel) {0};
        geng_io_quiet(geng_io_wait(fds[0], POLLIN, never, NULL), 1);
    }
    return (geng_cancel) {0};
}

static const struct {
    const char *name, *expected;
} EXPECTED[] = {
    {"order", "t0 t20 in:x"},
    {"timer-beside-io", "t10"},
    {"cancel-in-round", "a"},
    {"hangup", "hup"},
    {"io-only", "in:y"},
    {"quiet-answered", "t10 in:q t30"},
    {"quiet-loud-again", "in:y"},
};

static int entry(int argc, char **argv) {
    int status = geng_run_main(argc, argv, geng_task_binding(main_run, NULL));
    if (status != 0) return status;
    const char *expected = NULL;
    for (size_t k = 0; k < sizeof EXPECTED / sizeof EXPECTED[0]; k++)
        if (strcmp(EXPECTED[k].name, scenario) == 0) expected = EXPECTED[k].expected;
    if (expected == NULL) {
        printf("%s: no such scenario, or it should not have completed\n", scenario);
        return 2;
    }
    if (strcmp(seen, expected) != 0) {
        printf("%s: saw \"%s\", expected \"%s\"\n", scenario, seen, expected);
        return 2;
    }
    if (geng_argc() != argc || geng_argv() != argv || strcmp(geng_argv()[1], scenario) != 0) {
        printf("%s: the arguments were not kept\n", scenario);
        return 2;
    }
    printf("ok %s\n", scenario);
    return 0;
}

int main(int argc, char **argv) {
    if (argc != 2) {
        fprintf(stderr, "usage: loop <scenario>\n");
        return 2;
    }
    scenario = argv[1];
    return geng_main(argc, argv, entry);
}
