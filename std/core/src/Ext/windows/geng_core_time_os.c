/* `Time`'s rows that ask Windows (D499; geng-lang docs/m4-windows.md §WN14,
 * §WN24): the monotonic clock in milliseconds, the local offset in minutes,
 * the zone's rules (docs/time-zones.md), and the zone's name.
 *
 * The zone's name is `TZ`'s where it is set, as on Linux. Otherwise it is
 * Windows' zone ("Pacific Standard Time") named as IANA names it, from
 * CLDR's table (`geng_core_time_zones.c`, Dnene3): the row for the user's
 * country if there is one, else the zone's default. A zone the table does
 * not hold, or one whose daylight saving the user has turned off, which no
 * IANA name describes, is answered by its offset, which is `getZoneName`'s
 * answer on Linux too when it finds no name. */

#define WIN32_LEAN_AND_MEAN
/* GetDynamicTimeZoneInformationEffectiveYears is Windows 8's, which
 * mingw's default _WIN32_WINNT (Windows 10) declares; this file does not
 * set it, since the runtime's sources are built together and a lower one
 * here would lower it for every file after (os's pipes among them). */

#include <windows.h>

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#include "geng.h"

/* The performance counter in whole milliseconds, computed in integers. */
geng_cancel geng_core_time_monotonic(void *build, void *adapter, geng_wait *wait) {
    LARGE_INTEGER now, frequency;
    QueryPerformanceFrequency(&frequency);
    QueryPerformanceCounter(&now);
    int64_t f = frequency.QuadPart, c = now.QuadPart;
    int64_t millis = c / f * 1000 + c % f * 1000 / f;
    geng_succeed(wait, geng_call(build, adapter, (geng_slot[]) {geng_slot_I8(millis)}));
    return (geng_cancel) {0};
}

/* The local time now, read back as if it were UTC, less the time now. */
static int32_t offset_minutes(void) {
    __time64_t now = _time64(NULL);
    struct tm local;
    if (_localtime64_s(&local, &now) != 0) return 0;
    return (int32_t) ((_mkgmtime64(&local) - now) / 60);
}

static geng_bytes *text(const char *s, size_t n) {
    geng_bytes *b = geng_alloc(sizeof *b + n, GENG_HEADER_BYTES(sizeof *b + n));
    b->length = (int32_t) n;
    b->pad = 0;
    b->data = (uint8_t *) (b + 1);
    b->buffer = NULL;
    b->block = NULL;
    memcpy(b->data, s, n);
    return b;
}

/* POSIX's `[+-]h:mm:ss`, of `seconds`. */
static int clock_text(char *out, size_t n, long seconds) {
    const char *sign = seconds < 0 ? "-" : "";
    if (seconds < 0) seconds = -seconds;
    return snprintf(out, n, "%s%ld:%02ld:%02ld", sign, seconds / 3600, seconds / 60 % 60, seconds % 60);
}

/* A change of Windows' as POSIX writes one: `Mm.w.d` where Windows has the
 * month, the week (5 the last) and the weekday, or the day of the year, from
 * 0, where it has a date; then the local time, a time of 23:59:59.999 being
 * the end of the day. */
static int change_text(char *out, size_t n, const SYSTEMTIME *t) {
    long seconds = t->wHour * 3600L + t->wMinute * 60L + t->wSecond + (t->wMilliseconds >= 500 ? 1 : 0);
    char clock[32];
    clock_text(clock, sizeof clock, seconds);
    if (t->wYear == 0) return snprintf(out, n, "M%u.%u.%u/%s", t->wMonth, t->wDay, t->wDayOfWeek, clock);
    static const int before[] = {0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334};
    int y = t->wYear;
    int leap = (y % 4 == 0 && y % 100 != 0) || y % 400 == 0;
    int month = t->wMonth >= 1 && t->wMonth <= 12 ? t->wMonth : 1;
    int day = before[month - 1] + t->wDay - 1 + (leap && month > 2 ? 1 : 0);
    return snprintf(out, n, "%d/%s", day, clock);
}

/* A year's rule as POSIX writes it: Windows' bias is minutes west, as
 * POSIX's offsets are. Summer time starts in standard time and ends in summer
 * time in both. */
static int rule_text(char *out, size_t n, const TIME_ZONE_INFORMATION *tz, int summer) {
    char std[32], dst[32], starts[64], ends[64];
    clock_text(std, sizeof std, (tz->Bias + tz->StandardBias) * 60L);
    if (!summer || tz->DaylightDate.wMonth == 0 || tz->StandardDate.wMonth == 0)
        return snprintf(out, n, "<STD>%s", std);
    clock_text(dst, sizeof dst, (tz->Bias + tz->DaylightBias) * 60L);
    change_text(starts, sizeof starts, &tz->DaylightDate);
    change_text(ends, sizeof ends, &tz->StandardDate);
    return snprintf(out, n, "<STD>%s<DST>%s,%s,%s", std, dst, starts, ends);
}

/* The offset now, a newline and the zone's rules, as `Time.fromHost` reads
 * them (geng-lang docs/time-zones.md TZ4): `TZ` as a rule where it is set, as
 * the C library reads it; else Windows' rules for the zone, a `year Y R` line
 * for each year Windows keeps one, or one `rule R` where it keeps none; and the
 * standard offset alone where the user has turned summer time off. */
geng_cancel geng_core_time_here(void *build, void *adapter, geng_wait *wait) {
    char head[24];
    int head_n = snprintf(head, sizeof head, "%d\n", (int) offset_minutes());
    size_t cap = 4096, used = 0;
    char *rules = malloc(cap);
    /* without memory for the rules, the zone is the offset now */
    if (rules == NULL) {
        geng_succeed(wait, geng_call(build, adapter, (geng_slot[]) {geng_slot_P(text(head, (size_t) head_n))}));
        return (geng_cancel) {0};
    }
    memcpy(rules, head, (size_t) head_n);
    used = (size_t) head_n;
    const char *tz = getenv("TZ");
    DYNAMIC_TIME_ZONE_INFORMATION info;
    if (tz != NULL && tz[0] != 0) {
        if (tz[0] == ':') tz++;
        int n = snprintf(rules + used, cap - used, "rule %s", tz);
        if (n > 0 && (size_t) n < cap - used) used += (size_t) n;
    } else if (GetDynamicTimeZoneInformation(&info) != TIME_ZONE_ID_INVALID) {
        int summer = !info.DynamicDaylightTimeDisabled;
        DWORD first = 0, last = 0;
        if (summer && GetDynamicTimeZoneInformationEffectiveYears(&info, &first, &last) == ERROR_SUCCESS
            && first <= last && last - first < 400) {
            for (DWORD y = first; y <= last; y++) {
                TIME_ZONE_INFORMATION year;
                if (!GetTimeZoneInformationForYear((USHORT) y, &info, &year)) continue;
                char line[256];
                char rule[200];
                rule_text(rule, sizeof rule, &year, summer);
                int n = snprintf(line, sizeof line, "year %lu %s\n", (unsigned long) y, rule);
                if (n <= 0 || (size_t) n >= sizeof line) continue;
                if (used + (size_t) n >= cap) {
                    char *bigger = realloc(rules, (used + (size_t) n) * 2);
                    if (bigger == NULL) {
                        used = (size_t) head_n;
                        break;
                    }
                    rules = bigger;
                    cap = (used + (size_t) n) * 2;
                }
                memcpy(rules + used, line, (size_t) n);
                used += (size_t) n;
            }
        } else {
            TIME_ZONE_INFORMATION now;
            memcpy(&now, &info, sizeof now);
            char rule[200];
            rule_text(rule, sizeof rule, &now, summer);
            int n = snprintf(rules + used, cap - used, "rule %s", rule);
            if (n > 0 && (size_t) n < cap - used) used += (size_t) n;
        }
    }
    geng_bytes *b = text(rules, used);
    free(rules);
    geng_succeed(wait, geng_call(build, adapter, (geng_slot[]) {geng_slot_P(b)}));
    return (geng_cancel) {0};
}

typedef struct {
    const char *windows;
    const char *territory;
    const char *iana;
} geng_core_zone;

extern const geng_core_zone geng_core_zones[];
extern const int geng_core_zone_count;

/* The table's name for Windows' zone `key` in `territory`, else its default,
 * else NULL. */
static const char *iana_name(const char *key, const char *territory) {
    const char *fallback = NULL;
    for (int i = 0; i < geng_core_zone_count; i++) {
        const geng_core_zone *z = &geng_core_zones[i];
        if (strcmp(z->windows, key) != 0) continue;
        if (strcmp(z->territory, territory) == 0) return z->iana;
        if (strcmp(z->territory, "001") == 0) fallback = z->iana;
    }
    return fallback;
}

/* The user's country as two letters, or "001", which no row but a default
 * has. */
static void user_territory(char out[3]) {
    wchar_t iso[3];
    GEOID geo = GetUserGeoID(GEOCLASS_NATION);
    if (geo != GEOID_NOT_AVAILABLE && GetGeoInfoW(geo, GEO_ISO2, iso, 3, 0) == 3
        && iso[0] >= L'A' && iso[0] <= L'Z' && iso[1] >= L'A' && iso[1] <= L'Z') {
        out[0] = (char) iso[0];
        out[1] = (char) iso[1];
        out[2] = 0;
        return;
    }
    memcpy(out, "001", 3);
}

static geng_bytes *zone_name(void) {
    const char *tz = getenv("TZ");
    if (tz != NULL && tz[0] != 0) {
        if (tz[0] == ':') tz++;
        return text(tz, strlen(tz));
    }
    DYNAMIC_TIME_ZONE_INFORMATION info;
    if (GetDynamicTimeZoneInformation(&info) == TIME_ZONE_ID_INVALID) return NULL;
    if (info.DynamicDaylightTimeDisabled && info.DaylightDate.wMonth != 0) return NULL;
    /* The keys are ASCII, and no longer than the field. */
    char key[sizeof info.TimeZoneKeyName / sizeof info.TimeZoneKeyName[0]];
    size_t n = 0;
    for (; n + 1 < sizeof key && info.TimeZoneKeyName[n] != 0; n++) {
        if (info.TimeZoneKeyName[n] > 0x7E) return NULL;
        key[n] = (char) info.TimeZoneKeyName[n];
    }
    key[n] = 0;
    char territory[4];
    user_territory(territory);
    const char *name = iana_name(key, territory);
    return name != NULL ? text(name, strlen(name)) : NULL;
}

geng_cancel geng_core_time_getZoneName(void *name, void *name_adapter, void *offset, void *offset_adapter,
                                       geng_wait *wait) {
    geng_bytes *zone = zone_name();
    geng_succeed(wait, zone != NULL ? geng_call(name, name_adapter, (geng_slot[]) {geng_slot_P(zone)})
                                    : geng_call(offset, offset_adapter, (geng_slot[]) {geng_slot_I4(-offset_minutes())}));
    return (geng_cancel) {0};
}
