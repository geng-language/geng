/* Log's externs natively (geng-lang m2-beam-toptier.md D441, m3-native.md
 * D517): JavaScript's line on standard error, which is what a program run
 * from a terminal has, since there is no `logger` to hand a report to.
 *
 * The threshold is notice, OTP's default, unless GENG_LOG_LEVEL names another
 * level, read at the first line; setLevel moves it. A line is its time in
 * UTC, its level, its message and its fields, which the Geng side renders only
 * for a line `enabled` says is kept; the fields' Handle is the BEAM's and is
 * not read here. Each row answers at once, as D193's convention in C.
 *
 * The time is the runtime's wall clock (`geng_now_wall`), made a date here
 * rather than by the C library, which spells it differently on each platform
 * (geng-lang m4-windows.md §WN14). */

#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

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

/* The proleptic Gregorian date `days` after 1970-01-01, by Howard Hinnant's
 * `civil_from_days`. */
static void civil(int64_t days, int64_t *year, int *month, int *day) {
    days += 719468;
    int64_t era = (days >= 0 ? days : days - 146096) / 146097;
    int64_t doe = days - era * 146097;
    int64_t yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    int64_t doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    int64_t mp = (5 * doy + 2) / 153;
    *day = (int) (doy - (153 * mp + 2) / 5 + 1);
    *month = (int) (mp < 10 ? mp + 3 : mp - 9);
    *year = yoe + era * 400 + (*month <= 2);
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
    int64_t now = geng_now_wall();
    int64_t millis = now % 86400000, days = now / 86400000;
    if (millis < 0) {
        millis += 86400000;
        days--;
    }
    int64_t year;
    int month, day;
    civil(days, &year, &month, &day);
    int seconds = (int) (millis / 1000);
    fflush(stdout);
    fprintf(stderr, "%04lld-%02d-%02dT%02d:%02d:%02d.%03dZ %.*s ", (long long) year, month, day, seconds / 3600,
            seconds / 60 % 60, seconds % 60, (int) (millis % 1000), (int) l->length, l->data);
    /* the message's control characters escaped, as Log.js does, so that it
     * cannot start a line of its own (a security review's L8) */
    for (int32_t i = 0; i < m->length; i++) {
        unsigned char c = m->data[i];
        if (c == '\n') fputs("\\n", stderr);
        else if (c == '\r') fputs("\\r", stderr);
        else if (c == '\t') fputs("\\t", stderr);
        else if (c < 0x20 || c == 0x7f) fprintf(stderr, "\\x%02x", c);
        else fputc(c, stderr);
    }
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
