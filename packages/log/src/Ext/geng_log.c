/* Log's externs natively (geng-lang m2-beam-toptier.md D441, m3-native.md
 * D517): JavaScript's line on standard error, which is what a program run
 * from a terminal has, since there is no `logger` to hand a report to.
 *
 * The threshold is notice, OTP's default, unless GENG_LOG_LEVEL names another
 * level, read at the first line; setLevel moves it. A line is its time in
 * UTC, its level, its message and its fields, which the Geng side renders only
 * for a line `enabled` says is kept; the fields' Handle is the BEAM's and is
 * not read here. Each row answers at once, as D193's convention in C. */

#define _DEFAULT_SOURCE

#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#include "geng.h"

static const char *const levels[] = {"emergency", "alert", "critical", "error", "warning", "notice", "info", "debug"};
static int threshold = -1;

static int rank_of(const uint8_t *name, size_t length) {
    for (int i = 0; i < 8; i++) {
        if (strlen(levels[i]) != length) continue;
        size_t j = 0;
        while (j < length && tolower(name[j]) == levels[i][j]) j++;
        if (j == length) return i;
    }
    return -1;
}

static int current_threshold(void) {
    if (threshold < 0) {
        const char *env = getenv("GENG_LOG_LEVEL");
        int named = env ? rank_of((const uint8_t *) env, strlen(env)) : -1;
        threshold = named >= 0 ? named : 5;
    }
    return threshold;
}

geng_cancel geng_log_enabled(void *level, geng_wait *wait) {
    geng_bytes *l = level;
    int rank = rank_of(l->data, (size_t) l->length);
    geng_succeed(wait, geng_slot_I4(rank >= 0 && rank <= current_threshold() ? geng_true : geng_false));
    return (geng_cancel) {0};
}

geng_cancel geng_log_log(void *level, void *message, void *fields, void *rendered, geng_wait *wait) {
    (void) fields;
    geng_bytes *l = level, *m = message;
    struct timespec now;
    struct tm utc;
    char stamp[32];
    clock_gettime(CLOCK_REALTIME, &now);
    gmtime_r(&now.tv_sec, &utc);
    strftime(stamp, sizeof stamp, "%Y-%m-%dT%H:%M:%S", &utc);
    fflush(stdout);
    fprintf(stderr, "%s.%03ldZ %.*s %.*s", stamp, now.tv_nsec / 1000000, (int) l->length, l->data, (int) m->length, m->data);
    int32_t count = geng_array_length(rendered);
    void **items = geng_array_items(rendered);
    for (int32_t i = 0; i < count; i++) {
        geng_bytes *f = items[i];
        fprintf(stderr, " %.*s", (int) f->length, f->data);
    }
    fputc('\n', stderr);
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}

geng_cancel geng_log_setLevel(void *level, geng_wait *wait) {
    geng_bytes *l = level;
    int rank = rank_of(l->data, (size_t) l->length);
    if (rank >= 0) threshold = rank;
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}
